"""Ask Brew Buddy from the web page. The pipeline itself lives in brewbuddy/ (Part B).

PII is redacted before the question reaches the pipeline, so phone numbers, AWBs,
pincodes and emails never go to Gemini (CLAUDE.md rule 2).
"""

from __future__ import annotations

from typing import Any, Protocol

from common.pii import redact
from common.settings import ROOT_DIR

MAX_QUESTION_CHARS = 500
PUBLIC_FIELDS = ("answer", "route", "model", "served_model", "reason", "retrieved_ids",
                 "input_tokens", "output_tokens", "latency_s", "cost_inr")


class Bot(Protocol):
    def answer(self, question: str) -> dict[str, Any]: ...


_bot: Bot | None = None


class AssistantUnavailable(Exception):
    """Brew Buddy could not start (missing API key, KB index not built...)."""


def get_bot() -> Bot:
    """Built once per process: loading the KB and opening ChromaDB is not free."""
    global _bot
    if _bot is None:
        from brewbuddy.cache import AnswerCache
        from brewbuddy.pipeline import BrewBuddy
        # A separate cache file, so chatting in the demo never touches the eval runs.
        try:
            _bot = BrewBuddy.from_config(
                cache=AnswerCache(ROOT_DIR / ".cache" / "chat_cache.json"))
        except Exception as e:
            raise AssistantUnavailable(
                "Brew Buddy is not set up: check GEMINI_API_KEY in .env and run "
                "scripts/build_index.py.") from e
    return _bot


def ask(question: str, bot: Bot | None = None) -> dict[str, Any]:
    question = question.strip()[:MAX_QUESTION_CHARS]
    safe = redact(question)
    record = (bot or get_bot()).answer(safe)
    result = {k: record.get(k) for k in PUBLIC_FIELDS}
    result["cost_inr"] = round(result["cost_inr"] or 0.0, 5)
    result["redacted"] = safe != question
    return result
