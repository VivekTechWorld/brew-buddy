"""Chooses the small or large model with simple rules (free; no extra LLM call)."""

from __future__ import annotations

from dataclasses import dataclass

from brewbuddy.intents import Intent


@dataclass(frozen=True)
class Route:
    size: str      # "small" or "large"
    reason: str


def choose_model(question: str, intent: Intent, best_similarity: float, *,
                 min_similarity: float, long_question_words: int) -> Route:
    if intent.is_medical:
        return Route("large", "medical")
    if intent.is_angry:
        return Route("large", "angry")
    if best_similarity < min_similarity:
        return Route("large", "weak-retrieval")
    if len(question.split()) > long_question_words:
        return Route("large", "long-question")
    return Route("small", "simple")
