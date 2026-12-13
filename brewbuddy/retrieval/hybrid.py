"""Combines BM25 and vector results with Reciprocal Rank Fusion (RRF).

RRF score(doc) = sum over lists of 1 / (k + rank). It uses only ranks, so BM25 scores and
cosine similarities (different scales) never need to be normalised.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

from brewbuddy.kb import KBEntry
from brewbuddy.retrieval.bm25 import BM25Retriever
from brewbuddy.retrieval.vector_store import VectorStore


class QueryEmbedder(Protocol):
    def __call__(self, text: str) -> list[float]: ...


@dataclass
class RetrievalResult:
    entries: list[KBEntry]
    best_similarity: float          # best vector similarity (0..1); low = weak match
    bm25_ids: list[str] = field(default_factory=list)
    vector_ids: list[str] = field(default_factory=list)


def rrf_merge(ranked_lists: list[list[str]], k: int) -> list[str]:
    scores: dict[str, float] = {}
    for ranked in ranked_lists:
        for rank, doc_id in enumerate(ranked, start=1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores, key=lambda d: scores[d], reverse=True)


class HybridRetriever:
    def __init__(self, entries: list[KBEntry], store: VectorStore, embed_query: QueryEmbedder,
                 *, top_k: int, candidates: int, rrf_k: int) -> None:
        if store.count() == 0:
            raise RuntimeError("Vector store is empty. Run: python scripts/build_index.py")
        self._by_id = {e.id: e for e in entries}
        self._bm25 = BM25Retriever(entries)
        self._store = store
        self._embed_query = embed_query
        self._top_k, self._candidates, self._rrf_k = top_k, candidates, rrf_k

    def retrieve(self, question: str, force_ids: tuple[str, ...] = ()) -> RetrievalResult:
        bm25_ids = [i for i, _ in self._bm25.search(question, self._candidates)]
        vector_hits = self._store.query(self._embed_query(question), self._candidates)
        vector_ids = [i for i, _ in vector_hits]

        fused = rrf_merge([bm25_ids, vector_ids], self._rrf_k)
        # Forced entries (e.g. kb-003 for medical questions) go first; safety must not
        # depend on ranking luck. Then fill up to top_k from the fused ranking.
        chosen = list(dict.fromkeys([*force_ids, *fused]))[: max(self._top_k, len(force_ids))]

        return RetrievalResult(
            entries=[self._by_id[i] for i in chosen if i in self._by_id],
            best_similarity=max((s for _, s in vector_hits), default=0.0),
            bm25_ids=bm25_ids,
            vector_ids=vector_ids,
        )
