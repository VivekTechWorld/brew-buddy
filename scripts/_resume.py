"""Shared helpers for eval scripts: question sets, rubrics, result files, resumable saving."""

from __future__ import annotations

import json
import re
from pathlib import Path

from common.settings import ROOT_DIR

EVAL_DIR = ROOT_DIR / "eval"

# name -> (questions file, rubric file). "main" is the README table; "holdout" checks generalisation.
EVAL_SETS = {
    "main": ("questions.txt", "expected.md"),
    "holdout": ("holdout_questions.txt", "holdout_expected.md"),
}


def load_questions(eval_set: str = "main") -> list[str]:
    with open(EVAL_DIR / EVAL_SETS[eval_set][0], encoding="utf-8") as f:
        return [q.strip() for q in f if q.strip()]


def load_rubric(eval_set: str = "main") -> dict[int, dict]:
    """Row number -> {type, must, must_not, kb_ids} parsed from the markdown table."""
    rows = {}
    text = (EVAL_DIR / EVAL_SETS[eval_set][1]).read_text(encoding="utf-8")
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 6 and re.fullmatch(r"\d+", cells[0]):
            rows[int(cells[0])] = {"type": cells[2], "must": cells[3], "must_not": cells[4],
                                   "kb_ids": re.findall(r"kb-\d+", cells[5])}
    return rows


def results_path(kind: str, eval_set: str = "main") -> Path:
    """kind = 'baseline' | 'optimized'. Main set keeps the brief's file name."""
    suffix = "" if eval_set == "main" else f"_{eval_set}"
    return ROOT_DIR / f"results_{kind}{suffix}.json"


def load_done(path: Path) -> dict[str, dict]:
    """Answers already saved, keyed by question text."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["question"]: r for r in json.load(f)}


def save(path: Path, questions: list[str], done: dict[str, dict]) -> None:
    """Write results in question-file order (only the questions answered so far)."""
    rows = [done[q] for q in questions if q in done]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rows, f, indent=2, ensure_ascii=False)
