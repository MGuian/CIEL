"""SQLite persistence layer.

One short-lived connection per operation keeps this safe under Streamlit's
threaded script runs. Foreign keys cascade, so deleting a conversation also
deletes its messages and stored document text.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterator

from config.settings import get_settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    meta TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_messages_conv ON messages(conversation_id, id);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    filename TEXT NOT NULL,
    stored_path TEXT NOT NULL,
    text TEXT NOT NULL,
    char_count INTEGER NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_documents_conv ON documents(conversation_id, id);
"""


@dataclass
class Conversation:
    id: str
    title: str
    created_at: str
    updated_at: str


@dataclass
class Message:
    id: int
    role: str
    content: str
    created_at: str
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Document:
    id: int
    conversation_id: str
    filename: str
    stored_path: str
    char_count: int
    page_count: int
    text: str = ""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _connect() -> Iterator[sqlite3.Connection]:
    path = get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Create tables if they do not exist (idempotent)."""
    with _connect() as conn:
        conn.executescript(SCHEMA)


# --- Conversations -----------------------------------------------------------
def create_conversation(title: str) -> Conversation:
    conv = Conversation(uuid.uuid4().hex, title.strip() or "New chat", _now(), _now())
    with _connect() as conn:
        conn.execute(
            "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (conv.id, conv.title, conv.created_at, conv.updated_at),
        )
    return conv


def list_conversations() -> list[Conversation]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations "
            "ORDER BY updated_at DESC, rowid DESC"
        ).fetchall()
    return [Conversation(**dict(r)) for r in rows]


def get_conversation(conv_id: str) -> Conversation | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT id, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conv_id,),
        ).fetchone()
    return Conversation(**dict(row)) if row else None


def rename_conversation(conv_id: str, title: str) -> None:
    with _connect() as conn:
        conn.execute("UPDATE conversations SET title = ? WHERE id = ?", (title.strip() or "New chat", conv_id))


def delete_conversation(conv_id: str) -> None:
    with _connect() as conn:
        conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))


def _touch(conn: sqlite3.Connection, conv_id: str) -> None:
    conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (_now(), conv_id))


# --- Messages ----------------------------------------------------------------
def add_message(conv_id: str, role: str, content: str, meta: dict[str, Any] | None = None) -> None:
    with _connect() as conn:
        conn.execute(
            "INSERT INTO messages (conversation_id, role, content, meta, created_at) VALUES (?, ?, ?, ?, ?)",
            (conv_id, role, content, json.dumps(meta or {}), _now()),
        )
        _touch(conn, conv_id)


def get_messages(conv_id: str) -> list[Message]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, role, content, meta, created_at FROM messages WHERE conversation_id = ? ORDER BY id",
            (conv_id,),
        ).fetchall()
    messages = []
    for r in rows:
        try:
            meta = json.loads(r["meta"] or "{}")
        except json.JSONDecodeError:
            meta = {}
        messages.append(Message(r["id"], r["role"], r["content"], r["created_at"], meta))
    return messages


# --- Documents ---------------------------------------------------------------
def add_document(conv_id: str, filename: str, stored_path: str, text: str, page_count: int) -> Document:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO documents (conversation_id, filename, stored_path, text, char_count, page_count, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (conv_id, filename, stored_path, text, len(text), page_count, _now()),
        )
        _touch(conn, conv_id)
        doc_id = cur.lastrowid
    return Document(doc_id, conv_id, filename, stored_path, len(text), page_count, text)


def list_documents(conv_id: str, with_text: bool = True) -> list[Document]:
    cols = "id, conversation_id, filename, stored_path, char_count, page_count" + (", text" if with_text else "")
    with _connect() as conn:
        rows = conn.execute(
            f"SELECT {cols} FROM documents WHERE conversation_id = ? ORDER BY id", (conv_id,)
        ).fetchall()
    return [Document(**dict(r)) for r in rows]


def delete_document(doc_id: int) -> str | None:
    """Delete a document row and return its stored path (for file cleanup)."""
    with _connect() as conn:
        row = conn.execute("SELECT stored_path FROM documents WHERE id = ?", (doc_id,)).fetchone()
        conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    return row["stored_path"] if row else None
