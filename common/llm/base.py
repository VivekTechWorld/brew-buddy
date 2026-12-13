"""Provider-independent LLM interface. To add another provider, implement LLMClient."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class LLMResponse:
    text: str
    model: str
    input_tokens: int
    # Billed output = visible answer tokens + hidden "thinking" tokens (Gemini bills both as output).
    output_tokens: int
    thinking_tokens: int = 0
    # The model that ACTUALLY answered. Providers can silently redirect deprecated models
    # (e.g. gemini-3.7-flash -> gemini-3.8-flash), which changes price and quota.
    served_model: str = ""


class LLMClient(Protocol):
    def generate(
        self,
        *,
        model: str,
        system: str,
        user: str,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
        thinking_level: str | None = None,
    ) -> LLMResponse: ...
