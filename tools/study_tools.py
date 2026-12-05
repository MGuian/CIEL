"""Detect study-material requests (quiz, reviewer, flashcards, summary) and
build precise formatting instructions for the model."""
from __future__ import annotations

import re
from dataclasses import dataclass

_PATTERNS = [
    ("flashcards", r"\b(flash ?cards?|anki)\b"),
    ("quiz", r"\b(quiz|quizzes|exam questions?|practice (?:test|questions?|exam)|multiple[- ]choice|mcq|test me)\b"),
    ("reviewer", r"\b(reviewers?|review sheet|cheat ?sheet|study (?:guide|notes|material)s?|reviewer|key terms)\b"),
    ("summary", r"\b(summari[sz]e|summary|tl;?dr|key points|outline)\b"),
]
_COUNT_RE = re.compile(r"\b(\d{1,3})\s*(?:-|\s)?\s*(?:items?|questions?|cards?|flash ?cards?|problems?)\b", re.I)

_LABELS = {
    "quiz": "Quiz",
    "flashcards": "Flashcards",
    "reviewer": "Reviewer / study guide",
    "summary": "Summary",
}


@dataclass
class StudyTask:
    kind: str
    count: int | None

    @property
    def label(self) -> str:
        return _LABELS[self.kind]

    def summary(self) -> str:
        extra = f" ({self.count} items)" if self.count else ""
        return f"Formatting the answer as: {self.label}{extra}."

    def instruction(self, has_documents: bool) -> str:
        source = (
            "Base it on the uploaded documents and cite the page or section for each item (for example, 'p. 3'). "
            if has_documents
            else "No document is attached, so base it on the topic the student named and standard textbook knowledge. "
        )
        n = self.count
        if self.kind == "quiz":
            return (
                f"Study task: write a quiz of {n or 10} questions. {source}"
                "Mix multiple choice (4 options), true/false and short-answer or problem-solving items, "
                "ordered from easier to harder. Number every question. Do NOT reveal answers inline: "
                "put an '## Answer key' section at the end with the correct answer and a one-line explanation each."
            )
        if self.kind == "flashcards":
            return (
                f"Study task: create {n or 15} flashcards. {source}"
                "Use a markdown table with columns 'Front' and 'Back'. Keep each side short and testable."
            )
        if self.kind == "reviewer":
            return (
                f"Study task: write a reviewer (study guide). {source}"
                "Structure: key concepts grouped by topic, a glossary of key terms, important formulas or "
                "tables, common mistakes, and 5 self-check questions with answers at the end."
            )
        return (
            f"Study task: write a clear summary. {source}"
            "Open with a 2-3 sentence overview, then bullet the key points, then list anything unclear or missing."
        )


def detect_task(text: str) -> StudyTask | None:
    lowered = text.lower()
    for kind, pattern in _PATTERNS:
        if re.search(pattern, lowered):
            match = _COUNT_RE.search(lowered)
            count = min(int(match.group(1)), 50) if match else None
            return StudyTask(kind, count)
    return None
