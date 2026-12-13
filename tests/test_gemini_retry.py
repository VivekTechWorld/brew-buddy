"""Retry behaviour of GeminiClient, tested without network calls."""

import pytest
from google.genai import errors

from common.llm import gemini
from common.llm.gemini import GeminiClient, QuotaExhaustedError


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(gemini.time, "sleep", lambda s: None)  # don't actually wait
    return GeminiClient(api_key="test-key", max_retries=3)


def _error(code, quota_id="GenerateRequestsPerMinutePerProjectPerModel-FreeTier"):
    body = {"error": {"code": code, "message": "quota", "status": "RESOURCE_EXHAUSTED",
                      "details": [{"violations": [{"quotaId": quota_id}]}]}}
    return errors.ClientError(code, body) if code < 500 else errors.ServerError(code, body)


def test_daily_quota_stops_immediately(client):
    calls = []
    def call():
        calls.append(1)
        raise _error(429, "GenerateRequestsPerDayPerProjectPerModel-FreeTier")
    with pytest.raises(QuotaExhaustedError):
        client._with_retry(call)
    assert len(calls) == 1


def test_temporary_error_is_retried_then_succeeds(client):
    outcomes = [_error(503), _error(429), "ok"]
    def call():
        o = outcomes.pop(0)
        if isinstance(o, Exception):
            raise o
        return o
    assert client._with_retry(call) == "ok"


def test_non_retryable_error_raises_at_once(client):
    calls = []
    def call():
        calls.append(1)
        raise _error(400)
    with pytest.raises(errors.ClientError):
        client._with_retry(call)
    assert len(calls) == 1
