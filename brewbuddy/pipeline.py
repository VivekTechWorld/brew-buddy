"""Optimized Brew Buddy: rules -> cache -> retrieval (vector by default) -> routed LLM call.

Each answer returns a record with route, model, tokens, latency and cost, so the
evaluation can explain *where* the savings come from.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable

from brewbuddy.cache import AnswerCache
from brewbuddy.intents import detect, extract_order_id
from brewbuddy.kb import load_entries
from brewbuddy.prompts import build_system_prompt
from brewbuddy.retrieval.retriever import Retriever
from brewbuddy.retrieval.vector_store import ChromaVectorStore
from brewbuddy.router import choose_model
from common.config import load_yaml, model_name, temperature
from common.llm.base import LLMClient
from common.pricing import cost_inr

log = logging.getLogger(__name__)

MEDICAL_KB_ID = "kb-003"


class BrewBuddy:
    def __init__(self, llm: LLMClient, retriever: Retriever,
                 count_embed_tokens: Callable[[str], int],
                 cache: AnswerCache | None = None) -> None:
        self._llm = llm
        self._retriever = retriever
        self._count_embed_tokens = count_embed_tokens
        self._cache = cache
        self._cfg = load_yaml("routing.yaml")

    @classmethod
    def from_config(cls, cache: AnswerCache | None = None) -> "BrewBuddy":
        from common.llm.gemini import GeminiClient
        from common.settings import get_settings

        llm = GeminiClient()
        embed_model = model_name("embedding")
        cfg = load_yaml("routing.yaml")["retrieval"]

        def embed_query(text: str) -> list[float]:
            return llm.embed(model=embed_model, texts=[text], task_type="RETRIEVAL_QUERY")[0]

        def count_embed_tokens(text: str) -> int:
            try:
                return llm.count_tokens(model=embed_model, text=text)
            except Exception:  # some embedding models don't support countTokens
                return llm.count_tokens(model=model_name("small"), text=text)

        retriever = Retriever(
            load_entries(), ChromaVectorStore(get_settings().chroma_path), embed_query,
            mode=cfg["mode"], top_k=cfg["top_k"], candidates=cfg["candidates_per_retriever"],
            rrf_k=cfg["rrf_k"],
        )
        return cls(llm, retriever, count_embed_tokens, cache)

    def answer(self, question: str) -> dict[str, Any]:
        start = time.perf_counter()
        rec: dict[str, Any] = {
            "question": question, "answer": "", "route": "", "model": None,
            "served_model": None, "reason": "",
            "retrieved_ids": [], "best_similarity": None,
            "llm_input_tokens": 0, "embed_tokens": 0, "thinking_tokens": 0,
            "input_tokens": 0, "output_tokens": 0, "latency_s": 0.0, "cost_inr": 0.0,
        }
        replies = self._cfg["replies"]
        intent = detect(question)

        # 1. Order status -> fixed handover reply, no LLM call.
        if intent.is_order_status:
            order_id = extract_order_id(question)
            text = (replies["order_status_with_id"].format(order_id=order_id) if order_id
                    else replies["order_status"])
            rec.update(route="rule:order-status", answer=text.strip())
            return self._finish(rec, start)

        # 2. Cache.
        # "is not None", not "if self._cache": an EMPTY cache has len 0 and would be falsy.
        cached = self._cache.get(question) if self._cache is not None else None
        if cached:
            rec.update(route="cache", answer=cached)
            return self._finish(rec, start)

        embedded = False
        try:
            # 3. Retrieval (kb-003 always included for medical questions).
            force = (MEDICAL_KB_ID,) if intent.is_medical else ()
            result = self._retriever.retrieve(question, force_ids=force)
            embedded = True
            rec.update(retrieved_ids=[e.id for e in result.entries],
                       best_similarity=round(result.best_similarity, 3))

            # 4. Route to small or large model.
            router_cfg = self._cfg["router"]
            route = choose_model(question, intent, result.best_similarity,
                                 min_similarity=router_cfg["min_vector_similarity"],
                                 long_question_words=router_cfg["long_question_words"])
            model = model_name(route.size)

            # 5. LLM call.
            resp = self._llm.generate(
                model=model, system=build_system_prompt(result.entries, intent.is_hinglish),
                user=question,
                temperature=temperature(),
                max_output_tokens=self._cfg["llm"]["max_output_tokens"][route.size],
                thinking_level=self._cfg["llm"].get("thinking_level", {}).get(route.size),
            )
            rec.update(model=model, served_model=resp.served_model, reason=route.reason,
                       llm_input_tokens=resp.input_tokens,
                       output_tokens=resp.output_tokens, thinking_tokens=resp.thinking_tokens)
            if resp.text:
                rec.update(route=f"llm:{route.size}", answer=resp.text)
                if self._cache is not None:
                    self._cache.put(question, resp.text)
            else:  # tokens were still paid for, so they stay in the record
                rec.update(route="fallback:empty", answer=replies["fallback"].strip())
        except Exception as e:
            # One readable line; the full traceback only with LOG_LEVEL=DEBUG.
            log.warning("Brew Buddy fell back to the safe reply after %s: %s",
                        type(e).__name__, e)
            log.debug("Brew Buddy failure details", exc_info=True)
            rec.update(route="fallback:error", answer=replies["fallback"].strip())

        rec["latency_s"] = round(time.perf_counter() - start, 2)
        # Counting embedding tokens is a separate free API call, so it's done after the
        # latency timer stops (it would not happen in production).
        if embedded:
            rec["embed_tokens"] = self._count_embed_tokens(question)
        return self._finish(rec, start, latency_done=True)

    def _finish(self, rec: dict[str, Any], start: float, latency_done: bool = False) -> dict:
        if not latency_done:
            rec["latency_s"] = round(time.perf_counter() - start, 2)
        rec["input_tokens"] = rec["llm_input_tokens"] + rec["embed_tokens"]
        cost = 0.0
        if rec["model"]:
            cost += cost_inr(rec["model"], rec["llm_input_tokens"], rec["output_tokens"])
        if rec["embed_tokens"]:
            cost += cost_inr(model_name("embedding"), rec["embed_tokens"], 0)
        rec["cost_inr"] = cost
        return rec
