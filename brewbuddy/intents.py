"""Rule-based intent detection. Free and instant: no LLM call needed."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from common.config import load_yaml

HINGLISH_MIN_WORDS = 2
ORDER_ID_RE = re.compile(r"\bDB\d{4,}\b", re.IGNORECASE)


@dataclass(frozen=True)
class Intent:
    is_order_status: bool
    is_medical: bool
    is_angry: bool
    is_hinglish: bool = False


@lru_cache(maxsize=1)
def _patterns() -> dict[str, list[re.Pattern]]:
    raw = load_yaml("routing.yaml")["intents"]
    return {name: [re.compile(p, re.IGNORECASE) for p in pats] for name, pats in raw.items()}


@lru_cache(maxsize=1)
def _hinglish_words() -> frozenset[str]:
    return frozenset(load_yaml("routing.yaml")["hinglish_words"])


def _matches(kind: str, text: str) -> bool:
    return any(p.search(text) for p in _patterns()[kind])


def is_hinglish(text: str) -> bool:
    words = re.findall(r"[a-z]+", text.lower())
    return sum(w in _hinglish_words() for w in words) >= HINGLISH_MIN_WORDS


def detect(question: str) -> Intent:
    return Intent(
        is_order_status=_matches("order_status", question),
        is_medical=_matches("medical", question),
        is_angry=_matches("angry", question),
        is_hinglish=is_hinglish(question),
    )


def extract_order_id(question: str) -> str | None:
    """'status of db10233?' -> 'DB10233'. None if the question has no order ID."""
    match = ORDER_ID_RE.search(question)
    return match.group(0).upper() if match else None
