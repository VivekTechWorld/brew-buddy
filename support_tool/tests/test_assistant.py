"""Brew Buddy chat page: the pipeline is faked, so no API calls."""

import pytest
from rest_framework.test import APIClient

from assistant import services


class FakeBot:
    def __init__(self):
        self.asked = []

    def answer(self, question):
        self.asked.append(question)
        return {"question": question, "answer": "Steep 12–16 hours.", "route": "llm:small",
                "model": "small-model", "served_model": "small-model", "reason": "simple",
                "retrieved_ids": ["kb-002"], "input_tokens": 120, "output_tokens": 30,
                "latency_s": 0.8, "cost_inr": 0.0123456, "llm_input_tokens": 110}


@pytest.fixture
def bot(monkeypatch):
    fake = FakeBot()
    monkeypatch.setattr(services, "_bot", fake)
    return fake


def test_ask_returns_only_public_fields(bot):
    result = services.ask("How do I make cold brew?")
    assert result["answer"] == "Steep 12–16 hours." and result["route"] == "llm:small"
    assert "llm_input_tokens" not in result and "question" not in result
    assert result["cost_inr"] == 0.01235 and result["redacted"] is False


def test_personal_data_is_removed_before_the_ai_sees_it(bot):
    result = services.ask("My number is +91 98765 00011, AWB DL883201, pin 560034")
    assert bot.asked == ["My number is [phone], AWB [awb], pin [pincode]"]
    assert result["redacted"] is True


def test_chat_api(bot):
    res = APIClient().post("/api/v1/chat", {"question": "cold brew kitne din chalega?"},
                           format="json")
    assert res.status_code == 200 and res.json()["retrieved_ids"] == ["kb-002"]


def test_chat_api_rejects_empty_question(bot):
    assert APIClient().post("/api/v1/chat", {"question": "  "}, format="json").status_code == 400


def test_chat_api_says_when_not_set_up(monkeypatch):
    def broken():
        raise services.AssistantUnavailable("not set up")
    monkeypatch.setattr(services, "get_bot", broken)
    res = APIClient().post("/api/v1/chat", {"question": "hi"}, format="json")
    assert res.status_code == 503 and res.json()["detail"] == "not set up"
