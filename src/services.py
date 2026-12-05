"""Glue between the UI, the database and the file tools."""
from __future__ import annotations

import re
import shutil
import uuid
from pathlib import Path

from config.settings import MAX_DOCS_PER_CHAT, Settings
from database import db
from database.db import Conversation, Document, Message
from tools import file_processor


def make_title(text: str, limit: int = 48) -> str:
    one_line = re.sub(r"\s+", " ", text.strip())
    one_line = re.sub(r"```\w*", "", one_line).strip()
    if not one_line:
        return "New chat"
    return one_line if len(one_line) <= limit else one_line[: limit - 1].rstrip() + "…"


def _inside(base: Path, target: Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def ingest_files(conv_id: str, uploaded, settings: Settings) -> tuple[list[Document], list[str]]:
    """Validate, store and index uploaded files. Never raises for bad files."""
    added: list[Document] = []
    errors: list[str] = []
    existing = len(db.list_documents(conv_id, with_text=False))
    for upload in uploaded:
        if existing + len(added) >= MAX_DOCS_PER_CHAT:
            errors.append(f"{upload.name}: this chat already has {MAX_DOCS_PER_CHAT} documents. Remove one first.")
            continue
        try:
            extracted = file_processor.extract_text(upload.name, upload.getvalue(), settings.max_upload_bytes)
        except file_processor.FileProcessingError as exc:
            errors.append(f"{upload.name}: {exc}")
            continue
        except Exception:
            errors.append(f"{upload.name}: could not be processed.")
            continue
        folder = settings.uploads_dir / conv_id
        folder.mkdir(parents=True, exist_ok=True)
        stored = folder / f"{uuid.uuid4().hex[:8]}_{file_processor.safe_filename(upload.name)}"
        stored.write_bytes(upload.getvalue())
        added.append(db.add_document(conv_id, file_processor.safe_filename(upload.name), str(stored), extracted.text, extracted.pages))
    return added, errors


def remove_document(doc_id: int, settings: Settings) -> None:
    path = db.delete_document(doc_id)
    if path and _inside(settings.uploads_dir, Path(path)):
        Path(path).unlink(missing_ok=True)


def delete_conversation(conv_id: str, settings: Settings) -> None:
    db.delete_conversation(conv_id)
    folder = settings.uploads_dir / conv_id
    if folder.exists() and _inside(settings.uploads_dir, folder):
        shutil.rmtree(folder, ignore_errors=True)


def build_history(messages: list[Message]) -> list[tuple[str, str]]:
    """Messages to send to the model, skipping blocked/error exchanges."""
    kept: list[Message] = []
    for msg in messages:
        if msg.role == "assistant" and msg.meta.get("skip_context"):
            if kept and kept[-1].role == "user":
                kept.pop()
            continue
        kept.append(msg)
    return [(m.role, m.content) for m in kept]


def export_markdown(conv: Conversation, messages: list[Message]) -> str:
    lines = [f"# {conv.title}", ""]
    for msg in messages:
        who = "You" if msg.role == "user" else "C.I.E.L."
        lines += [f"**{who}:**", "", msg.content, ""]
        sources = msg.meta.get("sources") or []
        if sources:
            lines.append("Sources:")
            lines += [f"{i}. [{s['title']}]({s['url']})" for i, s in enumerate(sources, 1)]
            lines.append("")
    return "\n".join(lines)
