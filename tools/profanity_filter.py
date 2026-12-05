"""Lightweight profanity detection.

Whole-word matching avoids the "Scunthorpe problem" (innocent words that
contain a bad substring, like "computation"). Common obfuscations are handled:
leetspeak (sh1t), stretched letters (fuuuck) and simple endings (-ing, -ed).
Code blocks and inline code are ignored so identifiers do not trigger it.
The word list lives in ``config/profanity_words.txt`` and is easy to edit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from config.settings import get_settings

_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})
_TOKEN_RE = re.compile(r"[\w@$]+", re.UNICODE)
_CODE_RE = re.compile(r"```.*?```|`[^`\n]+`", re.DOTALL)
_SUFFIXES = ("ing", "ed", "er", "ers", "es", "s", "y")


@dataclass
class ProfanityResult:
    flagged: bool = False
    words: list[str] = field(default_factory=list)


@lru_cache(maxsize=4)
def _load(path: str) -> tuple[frozenset[str], tuple[str, ...]]:
    words: set[str] = set()
    stems: list[str] = []
    p = Path(path)
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            entry = line.strip().lower()
            if not entry or entry.startswith("#"):
                continue
            if entry.startswith("*"):
                stems.append(entry[1:])
            else:
                words.add(entry)
    return frozenset(words), tuple(stems)


def _normalize(token: str) -> list[str]:
    t = token.lower()
    if re.search(r"[a-z]", t):
        t = t.translate(_LEET)
    t = re.sub(r"[^a-z]", "", t)
    collapsed = re.sub(r"(.)\1{2,}", r"\1", t)
    return [t] if collapsed == t else [t, collapsed]


def _token_is_profane(token: str, words: frozenset[str], stems: tuple[str, ...]) -> bool:
    for form in _normalize(token):
        if not form:
            continue
        if form in words or any(stem in form for stem in stems):
            return True
        for suffix in _SUFFIXES:
            if form.endswith(suffix) and form[: -len(suffix)] in words:
                return True
    return False


def _lists() -> tuple[frozenset[str], tuple[str, ...]]:
    return _load(str(get_settings().profanity_path))


def check(text: str) -> ProfanityResult:
    """Return which words in ``text`` (outside code) are profane."""
    words, stems = _lists()
    prose = _CODE_RE.sub(" ", text)
    found = [m.group() for m in _TOKEN_RE.finditer(prose) if _token_is_profane(m.group(), words, stems)]
    return ProfanityResult(bool(found), found)


def censor(text: str) -> str:
    """Mask profane words in prose, leaving code untouched."""
    words, stems = _lists()

    def mask(match: re.Match) -> str:
        tok = match.group()
        return tok[0] + "*" * (len(tok) - 1) if _token_is_profane(tok, words, stems) else tok

    out, last = [], 0
    for m in _CODE_RE.finditer(text):
        out.append(_TOKEN_RE.sub(mask, text[last : m.start()]))
        out.append(m.group())
        last = m.end()
    out.append(_TOKEN_RE.sub(mask, text[last:]))
    return "".join(out)
