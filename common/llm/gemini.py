"""Gemini implementation of LLMClient, using the official google-genai SDK."""

from __future__ import annotations

import logging
import ssl
import time
from typing import Callable, TypeVar

from google import genai
from google.genai import errors, types

from common.llm.base import LLMResponse
from common.settings import get_settings

log = logging.getLogger(__name__)

T = TypeVar("T")

RETRYABLE_CODES = {429, 500, 503}  # rate limit / temporary server errors


def _network_errors() -> tuple[type[BaseException], ...]:
    """Connection drops, TLS EOFs and timeouts: the request never got an answer, so trying again
    usually works. google-genai uses httpx or httpx2 depending on the version, so accept both."""
    found: list[type[BaseException]] = [ConnectionError, TimeoutError, ssl.SSLError]
    for module_name in ("httpx", "httpx2"):
        try:
            module = __import__(module_name)
        except ImportError:
            continue
        found += [module.NetworkError, module.TimeoutException, module.RemoteProtocolError]
    return tuple(found)


NETWORK_ERRORS = _network_errors()


class QuotaExhaustedError(RuntimeError):
    """A daily quota is used up. Retrying within seconds can't help, so we stop at once."""


def _is_daily_quota(e: errors.APIError) -> bool:
    # Gemini puts the quota id (e.g. "GenerateRequestsPerDayPerProjectPerModel-FreeTier") in the body.
    return e.code == 429 and "PerDay" in str(e)


class GeminiClient:
    def __init__(self, api_key: str | None = None, max_retries: int = 4) -> None:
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
        thinking_level: str | None = None,
    ) -> LLMResponse:
        """thinking_level: None = model default, else e.g. "low" (Gemini 3.x). Thinking tokens
        are billed as output, so capping them is a direct cost lever."""
        config = types.GenerateContentConfig(
            system_instruction=system,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
            thinking_config=(types.ThinkingConfig(thinking_level=thinking_level.upper())
                             if thinking_level else None),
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
            served_model=getattr(resp, "model_version", None) or model,
        )

    def embed(self, *, model: str, texts: list[str], task_type: str) -> list[list[float]]:
        """task_type: 'RETRIEVAL_DOCUMENT' for KB entries, 'RETRIEVAL_QUERY' for questions."""
        resp = self._with_retry(
            lambda: self._client.models.embed_content(
                model=model,
                contents=texts,
                config=types.EmbedContentConfig(task_type=task_type),
            )
        )
        return [list(e.values) for e in resp.embeddings]

    def count_tokens(self, *, model: str, text: str) -> int:
        """Free API call. Used for embedding cost, because embed responses carry no token usage."""
        return self._with_retry(
            lambda: self._client.models.count_tokens(model=model, contents=text)
        ).total_tokens or 0

    def _with_retry(self, call: Callable[[], T]) -> T:
        for attempt in range(self._max_retries + 1):
            try:
                return call()
            except errors.APIError as e:
                if _is_daily_quota(e):
                    raise QuotaExhaustedError(
                        "Gemini DAILY quota used up for this model (free tier). Wait for the reset, "
                        "switch the model in config/models.yaml, or enable billing. "
                        f"Details: {e.message}"
                    ) from e
                if e.code not in RETRYABLE_CODES or attempt == self._max_retries:
                    raise
                reason = f"Gemini error {e.code}"
            except NETWORK_ERRORS as e:
                if attempt == self._max_retries:
                    raise
                reason = f"network error ({type(e).__name__})"
            wait = 2 ** (attempt + 1)
            log.warning("%s (attempt %s/%s), retrying in %ss",
                        reason, attempt + 1, self._max_retries + 1, wait)
            time.sleep(wait)
        raise AssertionError("unreachable")
