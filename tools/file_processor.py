"""Read PDF and DOCX uploads into plain text the model can use as context."""
from __future__ import annotations

import io
import re
from dataclasses import dataclass
from pathlib import Path

from config.settings import SUPPORTED_EXTENSIONS


class FileProcessingError(Exception):
    """Base error; its message is safe to show to the user."""


class UnsupportedFileError(FileProcessingError):
    pass


class FileTooLargeError(FileProcessingError):
    pass


class EmptyDocumentError(FileProcessingError):
    pass


@dataclass
class ExtractedDocument:
    text: str
    pages: int = 0


@dataclass
class DocumentText:
    """A document ready to be placed in the model context."""

    name: str
    text: str


def safe_filename(name: str) -> str:
    """Strip any path and unsafe characters from an uploaded filename."""
    base = Path(name.replace("\\", "/")).name
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", base).strip("._") or "document"
    stem, dot, ext = cleaned.rpartition(".")
    if not dot:
        return cleaned[:80]
    return f"{stem[:70]}.{ext.lower()}"


def extract_text(filename: str, data: bytes, max_bytes: int) -> ExtractedDocument:
    ext = Path(filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileError(
            f"Unsupported file type '{ext or 'unknown'}'. Upload a PDF or DOCX file."
        )
    if not data:
        raise EmptyDocumentError("The file is empty.")
    if len(data) > max_bytes:
        raise FileTooLargeError(f"The file is larger than the {max_bytes // (1024 * 1024)} MB limit.")
    if ext == ".pdf":
        return _read_pdf(data)
    return _read_docx(data)


def _read_pdf(data: bytes) -> ExtractedDocument:
    if not data.lstrip()[:5].startswith(b"%PDF"):
        raise UnsupportedFileError("This file has a .pdf name but is not a valid PDF.")
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted and not reader.decrypt(""):
            raise UnsupportedFileError("This PDF is password-protected. Remove the password and upload it again.")
        parts = []
        for number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            if text:
                parts.append(f"[Page {number}]\n{text}")
        page_count = len(reader.pages)
    except FileProcessingError:
        raise
    except Exception as exc:  # corrupted file, missing crypto backend, etc.
        raise UnsupportedFileError(f"Could not read this PDF ({type(exc).__name__}). It may be corrupted.") from exc
    if not parts:
        raise EmptyDocumentError(
            "No selectable text found. This PDF looks like a scan of images; run OCR on it first."
        )
    return ExtractedDocument("\n\n".join(parts), page_count)


def _read_docx(data: bytes) -> ExtractedDocument:
    if not data.startswith(b"PK"):
        raise UnsupportedFileError("This file has a .docx name but is not a valid Word document.")
    try:
        from docx import Document
        from docx.table import Table
        from docx.text.paragraph import Paragraph

        doc = Document(io.BytesIO(data))
        lines: list[str] = []
        for child in doc.element.body.iterchildren():
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "p":
                para = Paragraph(child, doc)
                text = para.text.strip()
                if not text:
                    continue
                style = (para.style.name if para.style is not None else "") or ""
                if style.lower().startswith("heading"):
                    level = "".join(ch for ch in style if ch.isdigit()) or "1"
                    text = f"{'#' * min(int(level), 4)} {text}"
                lines.append(text)
            elif tag == "tbl":
                table = Table(child, doc)
                for row in table.rows:
                    cells = [c.text.strip().replace("\n", " ") for c in row.cells]
                    if any(cells):
                        lines.append(" | ".join(cells))
    except Exception as exc:
        raise UnsupportedFileError(f"Could not read this DOCX ({type(exc).__name__}). It may be corrupted.") from exc
    if not lines:
        raise EmptyDocumentError("The document has no readable text.")
    return ExtractedDocument("\n".join(lines), 0)


def build_document_context(docs: list[DocumentText], max_chars: int) -> tuple[str, bool]:
    """Join documents into one prompt block, trimming fairly to ``max_chars``.

    Short documents are kept whole; the remaining budget is shared by the
    longer ones. Returns ``(context, was_truncated)``.
    """
    if not docs:
        return "", False
    remaining = max_chars
    left = len(docs)
    allowance: dict[int, int] = {}
    for idx in sorted(range(len(docs)), key=lambda i: len(docs[i].text)):
        share = remaining // left
        allowance[idx] = min(len(docs[idx].text), share)
        remaining -= allowance[idx]
        left -= 1
    truncated = False
    blocks = []
    for idx, doc in enumerate(docs):
        text = doc.text
        if len(text) > allowance[idx]:
            text = text[: allowance[idx]] + "\n[... document truncated to fit the context limit ...]"
            truncated = True
        name = doc.name.replace('"', "'")
        blocks.append(f'<document name="{name}">\n{text}\n</document>')
    return "\n\n".join(blocks), truncated
