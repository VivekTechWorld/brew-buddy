"""Keyword half of hybrid retrieval. Runs locally, costs nothing."""

from __future__ import annotations

import re

from rank_bm25 import BM25Okapi

from brewbuddy.kb import KBEntry

# Common words that carry no meaning for search (English + Hinglish fillers).
STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "be", "to", "of", "in", "on", "for", "and", "or", "it",
    "i", "my", "me", "you", "your", "do", "does", "can", "how", "what", "with", "this", "that",
    "hai", "hain", "ka", "ke", "ki", "ko", "mein", "me", "se", "kya", "ek", "aur", "bhi", "toh",
}


def tokenise(text: str) -> list[str]:
    return [t for t in re.findall(r"\w+", text.lower()) if t not in STOPWORDS]


class BM25Retriever:
    def __init__(self, entries: list[KBEntry]) -> None:
        self._ids = [e.id for e in entries]
        # Topic is included so e.g. "caffeine" matches the caffeine entries strongly.
        self._bm25 = BM25Okapi([tokenise(f"{e.topic} {e.text}") for e in entries])

    def search(self, question: str, top_k: int) -> list[tuple[str, float]]:
        scores = self._bm25.get_scores(tokenise(question))
        ranked = sorted(zip(self._ids, scores), key=lambda x: x[1], reverse=True)
        return [(i, float(s)) for i, s in ranked[:top_k] if s > 0]
