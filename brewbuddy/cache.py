"""Answer cache for repeated questions.

Matching is on a *normalised* question (lowercase, no punctuation, single spaces), so
"How long does cold brew last?" and "how long does cold brew last" share an entry.
It does NOT catch paraphrases — that would need an embedding-similarity cache.
"""

from __future__ import annotations

import json
import re
from pathlib import Path


def normalise(question: str) -> str:
    text = re.sub(r"[^\w\s]", " ", question.lower())
    return " ".join(text.split())


class AnswerCache:
    def __init__(self, path: Path | None = None) -> None:
        self._path = path
        self._data: dict[str, str] = {}
        if path and path.exists():
            self._data = json.loads(path.read_text(encoding="utf-8"))

    def get(self, question: str) -> str | None:
        return self._data.get(normalise(question))

    def put(self, question: str, answer: str) -> None:
        self._data[normalise(question)] = answer
        self._save()

    def clear(self) -> None:
        self._data = {}
        self._save()

    def __len__(self) -> int:
        return len(self._data)

    def _save(self) -> None:
        if self._path:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(self._data, indent=2, ensure_ascii=False), "utf-8")
