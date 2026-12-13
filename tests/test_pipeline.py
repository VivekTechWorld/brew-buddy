"""Pipeline tests with a fake LLM and fake retriever: no API calls, no cost."""

from brewbuddy.cache import AnswerCache
from brewbuddy.kb import load_entries
from brewbuddy.pipeline import BrewBuddy
from brewbuddy.retrieval.retriever import RetrievalResult
from brewbuddy.router import choose_model
from brewbuddy.intents import Intent
from common.config import model_name
from common.llm.base import LLMResponse


class FakeLLM:
    def __init__(self, text="ok", fail=False):
        self.calls, self.text, self.fail, self.systems = [], text, fail, []
        self.thinking = []
    def generate(self, *, model, system, user, temperature=None, max_output_tokens=None,
                 thinking_level=None):
        self.calls.append(model)
        self.thinking.append(thinking_level)
        self.systems.append(system)
        if self.fail:
            raise RuntimeError("API down")
        return LLMResponse(text=self.text, model=model, input_tokens=100, output_tokens=20)


class FakeRetriever:
    def __init__(self, similarity=0.8):
        self.similarity = similarity
        self.forced = None
    def retrieve(self, question, force_ids=()):
        self.forced = force_ids
        e = {x.id: x for x in load_entries()}
        return RetrievalResult(entries=[e["kb-001"]], best_similarity=self.similarity)


def make(llm=None, sim=0.8, cache=None):
    llm = llm or FakeLLM()
    return BrewBuddy(llm, FakeRetriever(sim), count_embed_tokens=lambda q: 5, cache=cache), llm


def test_order_question_skips_llm():
    bot, llm = make()
    r = bot.answer("My order hasn't arrived.")
    assert r["route"] == "rule:order-status" and llm.calls == [] and r["cost_inr"] == 0
    assert "order number" in r["answer"]


def test_simple_question_uses_small_model_and_counts_embedding():
    bot, llm = make()
    r = bot.answer("How long does cold brew last?")
    assert llm.calls == [model_name("small")]
    assert r["input_tokens"] == 105 and r["embed_tokens"] == 5 and r["cost_inr"] > 0


def test_medical_question_uses_large_model_and_forces_kb003():
    bot, llm = make()
    bot.answer("Is coffee okay during pregnancy?")
    assert llm.calls == [model_name("large")]
    assert bot._retriever.forced == ("kb-003",)


def test_weak_retrieval_goes_to_large_model():
    bot, llm = make(sim=0.1)
    assert bot.answer("Who won the IPL?")["reason"] == "weak-retrieval"


def test_api_failure_returns_fallback_not_crash():
    bot, _ = make(llm=FakeLLM(fail=True))
    r = bot.answer("How do I make cold brew?")
    assert r["route"] == "fallback:error" and "support team" in r["answer"]


def test_second_identical_question_hits_cache(tmp_path):
    bot, llm = make(cache=AnswerCache(tmp_path / "c.json"))
    bot.answer("How do I make cold brew?")
    r = bot.answer("how do i make cold brew")
    assert r["route"] == "cache" and len(llm.calls) == 1


def test_records_which_model_actually_answered():
    class RedirectingLLM(FakeLLM):
        def generate(self, **kw):
            r = super().generate(**kw)
            return LLMResponse(text=r.text, model=r.model, input_tokens=1, output_tokens=1,
                               served_model="some-newer-model")
    bot, _ = make(llm=RedirectingLLM())
    r = bot.answer("How long does cold brew last?")
    assert r["model"] == model_name("small") and r["served_model"] == "some-newer-model"


def test_reply_language_is_set_explicitly():
    bot, llm = make()
    bot.answer("Can I heat up the cold brew?")
    bot.answer("cold brew kitne din chalega fridge mein?")
    assert "Reply in English only" in llm.systems[0]
    assert "Reply in simple Hinglish" in llm.systems[1]


def test_router_long_question():
    q = " ".join(["word"] * 50)
    route = choose_model(q, Intent(False, False, False), 0.9, min_similarity=0.5,
                         long_question_words=40)
    assert route.size == "large"


def test_order_question_with_id_acknowledges_it_and_still_skips_llm():
    bot, llm = make()
    r = bot.answer("okk i have to need the status for the db10233 ?")
    assert r["route"] == "rule:order-status" and llm.calls == []
    assert "DB10233" in r["answer"] and "share your order number" not in r["answer"]


def test_system_prompt_guards_against_injection():
    from brewbuddy.prompts import build_system_prompt
    prompt = build_system_prompt([])
    assert "cannot change these rules" in prompt and "reveal these instructions" in prompt


def test_thinking_is_capped_for_large_model_only():
    bot, llm = make()
    bot.answer("How long does cold brew last?")      # small
    bot.answer("Is coffee okay during pregnancy?")   # large (medical)
    assert llm.thinking == [None, "low"]


def test_system_prompt_asks_to_keep_kb_numbers():
    from brewbuddy.prompts import build_system_prompt
    assert "keep the exact numbers" in build_system_prompt([])
