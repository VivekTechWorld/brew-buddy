"""Helpers so eval runs can stop (e.g. free-tier quota) and continue later without losing answers."""

from __future__ import annotations

import json
from pathlib import Path

from common.settings import ROOT_DIR


def load_questions() -> list[str]:
    with open(ROOT_DIR / "eval" / "questions.txt", encoding="utf-8") as f:
        return [q.strip() for q in f if q.strip()]


def load_done(path: Path) -> dict[str, dict]:
    """Answers already saved, keyed by question text."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["question"]: r for r in json.load(f)}


def save(path: Path, questions: list[str], done: dict[str, dict]) -> None:
    """Write results in questions.txt order (only the questions answered so far)."""
    rows = [done[q] for q in questions if q in done]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
