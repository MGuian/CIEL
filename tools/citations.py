"""Turn Gemini's Google Search grounding metadata into verifiable citations,
and flag answers that mention references we could not verify."""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any
from urllib.parse import urlparse


@dataclass
class Source:
    title: str
    url: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


def extract_sources(metadata: Any) -> tuple[list[Source], dict[int, int]]:
    """Return de-duplicated sources and a map of grounding-chunk index -> source index."""
    sources: list[Source] = []
    seen: dict[str, int] = {}
    index_map: dict[int, int] = {}
    for i, chunk in enumerate(getattr(metadata, "grounding_chunks", None) or []):
        web = getattr(chunk, "web", None)
        url = getattr(web, "uri", None)
        if not url:
            continue
        if url not in seen:
            seen[url] = len(sources)
            title = getattr(web, "title", None) or urlparse(url).netloc or "Source"
            sources.append(Source(title=title, url=url))
        index_map[i] = seen[url]
    return sources, index_map


def add_inline_markers(text: str, metadata: Any, sources: list[Source], index_map: dict[int, int]) -> str:
    """Insert [n] links after the sentences Gemini says each source supports."""
    inserts: list[tuple[int, str]] = []
    raw = text.encode("utf-8")
    for support in getattr(metadata, "grounding_supports", None) or []:
        end = getattr(getattr(support, "segment", None), "end_index", None)
        numbers = sorted({index_map[i] + 1 for i in (getattr(support, "grounding_chunk_indices", None) or []) if i in index_map})
        if end is None or not numbers or end > len(raw):
            continue
        links = "".join(f"[\\[{n}\\]]({sources[n - 1].url.replace(')', '%29')})" for n in numbers)
        inserts.append((end, " " + links))
    if not inserts:
        return text
    pieces, last = [], 0
    for end, marker in sorted(inserts, key=lambda item: item[0]):
        if end < last:
            continue
        pieces.append(raw[last:end])
        pieces.append(marker.encode("utf-8"))
        last = end
    pieces.append(raw[last:])
    try:
        return b"".join(pieces).decode("utf-8")
    except UnicodeDecodeError:  # an offset landed inside a character: skip markers
        return text


_CITATION_HINTS = re.compile(
    r"(\bet al\b|\bdoi\b|\bisbn\b|\bieee\b|\bacm\b|according to|textbook|\bproceedings\b|\bjournal\b|"
    r"\(\s*(?:19|20)\d{2}\s*\)|https?://|\breferences?\b)",
    re.IGNORECASE,
)

UNVERIFIED_NOTICE = (
    "No sources could be verified for this answer. Treat any named books, papers, authors, "
    "or statistics as unconfirmed and check them before citing."
)


def needs_verification_notice(text: str) -> bool:
    return bool(_CITATION_HINTS.search(text))
