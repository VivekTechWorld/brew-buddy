"""Rule-based intent detection. Free and instant: no LLM call needed."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from common.config import load_yaml


@dataclass(frozen=True)
class Intent:
    is_order_status: bool
    is_medical: bool
    is_angry: bool


@lru_cache(maxsize=1)
def _patterns() -> dict[str, list[re.Pattern]]:
    raw = load_yaml("routing.yaml")["intents"]
    return {name: [re.compile(p, re.IGNORECASE) for p in pats] for name, pats in raw.items()}


def _matches(kind: str, text: str) -> bool:
    return any(p.search(text) for p in _patterns()[kind])


def detect(question: str) -> Intent:
    return Intent(
        is_order_status=_matches("order_status", question),
        is_medical=_matches("medical", question),
        is_angry=_matches("angry", question),
    )
