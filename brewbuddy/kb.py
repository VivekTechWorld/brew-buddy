"""Loads knowledge-base entries from kb/*.yaml (one entry per file)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from common.settings import ROOT_DIR

KB_DIR = ROOT_DIR / "kb"


@dataclass(frozen=True)
class KBEntry:
    id: str
    topic: str
    text: str

    def as_context(self) -> str:
        """How an entry is shown to the LLM."""
        return f"[{self.id} | {self.topic}] {self.text}"


def load_entries(kb_dir: Path = KB_DIR) -> list[KBEntry]:
    entries = []
    for path in sorted(kb_dir.glob("*.yaml")):
        with open(path, encoding="utf-8") as f:
            data = yaml.safe_load(f)
        entries.append(
            KBEntry(id=data["id"], topic=data["topic"], text=" ".join(data["text"].split()))
        )
    return entries
