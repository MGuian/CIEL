"""Central configuration for C.I.E.L.

All secrets (especially the Gemini API key) are read from environment
variables, which are loaded from a local ``.env`` file. Nothing sensitive is
ever hardcoded in the source code.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"

SUPPORTED_EXTENSIONS = (".pdf", ".docx")
MAX_DOCS_PER_CHAT = 10
PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here", "your-api-key", "changeme"}


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return max(value, minimum)


def _env_float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except ValueError:
        value = default
    return min(max(value, 0.0), 2.0)


def _env_bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def _env_path(name: str, default: Path) -> Path:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    path = Path(raw).expanduser()
    return path if path.is_absolute() else ROOT_DIR / path


@dataclass(frozen=True)
class Settings:
    """Runtime settings. The API key is hidden from ``repr`` on purpose."""

    gemini_api_key: str = field(repr=False)
    gemini_model: str
    temperature: float
    use_search_grounding: bool
    max_upload_mb: int
    max_context_chars: int
    max_history_messages: int
    max_input_chars: int
    db_path: Path
    uploads_dir: Path
    skill_path: Path
    profanity_path: Path

    @property
    def has_api_key(self) -> bool:
        return self.gemini_api_key.strip().lower() not in PLACEHOLDER_KEYS

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


def get_settings() -> Settings:
    """Build settings from the environment (cheap; safe to call every rerun)."""
    load_dotenv(ENV_PATH, override=False)
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash").strip() or "gemini-2.5-flash",
        temperature=_env_float("GEMINI_TEMPERATURE", 0.4),
        use_search_grounding=_env_bool("CIEL_USE_SEARCH_GROUNDING", True),
        max_upload_mb=_env_int("CIEL_MAX_UPLOAD_MB", 10),
        max_context_chars=_env_int("CIEL_MAX_CONTEXT_CHARS", 150_000, minimum=5_000),
        max_history_messages=_env_int("CIEL_MAX_HISTORY_MESSAGES", 30, minimum=2),
        max_input_chars=_env_int("CIEL_MAX_INPUT_CHARS", 8_000, minimum=200),
        db_path=_env_path("CIEL_DB_PATH", ROOT_DIR / "database" / "ciel.db"),
        uploads_dir=_env_path("CIEL_UPLOADS_DIR", ROOT_DIR / "uploads"),
        skill_path=ROOT_DIR / "skill.md",
        profanity_path=ROOT_DIR / "config" / "profanity_words.txt",
    )
