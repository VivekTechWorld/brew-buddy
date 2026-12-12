"""Gemini implementation of LLMClient, using the official google-genai SDK."""

from __future__ import annotations

import logging
import time
from typing import Callable, TypeVar

from google import genai
from google.genai import errors, types

from common.llm.base import LLMResponse
from common.settings import get_settings

log = logging.getLogger(__name__)

T = TypeVar("T")

RETRYABLE_CODES = {429, 500, 503}  # rate limit / temporary server errors


class GeminiClient:
    def __init__(self, api_key: str | None = None, max_retries: int = 2) -> None:
        key = api_key or get_settings().gemini_api_key
        if not key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and add your key."
            )
        self._client = genai.Client(api_key=key)
        self._max_retries = max_retries

    @property
    def raw(self) -> genai.Client:
        """The underlying SDK client (used by scripts such as check_models.py)."""
        return self._client

    def generate(
        self,
        *,
        model: str,
        system: str,
        user: str,
        temperature: float | None = None,
        max_output_tokens: int | None = None,
    ) -> LLMResponse:
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        resp = self._with_retry(
            lambda: self._client.models.generate_content(model=model, contents=user, config=config)
        )
        usage = resp.usage_metadata
        visible = (usage.candidates_token_count or 0) if usage else 0
        thinking = (usage.thoughts_token_count or 0) if usage else 0
        return LLMResponse(
            text=(resp.text or "").strip(),
            model=model,
            input_tokens=(usage.prompt_token_count or 0) if usage else 0,
            output_tokens=visible + thinking,
            thinking_tokens=thinking,
        )

    def _with_retry(self, call: Callable[[], T]) -> T:
        for attempt in range(self._max_retries + 1):
            try:
                return call()
            except errors.APIError as e:
                if e.code not in RETRYABLE_CODES or attempt == self._max_retries:
                    raise
                wait = 2 ** (attempt + 1)
                log.warning("Gemini error %s, retrying in %ss", e.code, wait)
                time.sleep(wait)
        raise AssertionError("unreachable")
