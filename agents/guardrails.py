"""Input and output guardrails."""
from __future__ import annotations

from dataclasses import dataclass

from tools import profanity_filter

PROFANITY_REPLY = (
    "I keep things respectful so I can actually help. Could you rephrase that without the "
    "strong language? If a bug, lab, or deadline has you frustrated, just tell me what is going "
    "on and we will work through it step by step."
)


@dataclass
class Verdict:
    allowed: bool
    reply: str | None = None
    reason: str | None = None


def check_user_input(text: str) -> Verdict:
    if profanity_filter.check(text).flagged:
        return Verdict(False, PROFANITY_REPLY, "profanity")
    return Verdict(True)


def sanitize_output(text: str) -> str:
    """Mask profanity in the model's prose (code blocks are left alone)."""
    return profanity_filter.censor(text)
