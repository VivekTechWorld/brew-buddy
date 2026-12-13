from brewbuddy.cache import AnswerCache, normalise
from brewbuddy.indexer import sync_index
from brewbuddy.kb import KBEntry, load_entries
from brewbuddy.retrieval.bm25 import BM25Retriever
import pytest

from brewbuddy.retrieval.retriever import Retriever, rrf_merge


def test_rrf_rewards_docs_ranked_well_in_both_lists():
    merged = rrf_merge([["a", "b", "c"], ["b", "a", "d"]], k=60)
    assert set(merged[:2]) == {"a", "b"}
    assert merged.index("c") > 1 and merged.index("d") > 1


def test_bm25_finds_exact_terms():
    hits = BM25Retriever(load_entries()).search("BREW15 discount code", top_k=3)
    assert hits[0][0] == "kb-014"


class FakeStore:
    """In-memory stand-in for ChromaVectorStore."""
    def __init__(self, hits=None):
        self.hits, self.data = hits or [], {}
    def upsert(self, ids, documents, embeddings, metadatas):
        for i, m in zip(ids, metadatas):
            self.data[i] = m["hash"]
    def delete(self, ids):
        for i in ids:
            self.data.pop(i, None)
    def query(self, embedding, top_k):
        return self.hits[:top_k]
    def hashes(self):
        return dict(self.data)
    def count(self):
        return max(len(self.data), len(self.hits))


def _retriever(mode, hits):
    return Retriever(load_entries(), FakeStore(hits=hits), lambda q: [0.0],
                     mode=mode, top_k=3, candidates=5, rrf_k=60)


@pytest.mark.parametrize("mode", ["vector", "hybrid"])
def test_forced_medical_entry_always_included(mode):
    r = _retriever(mode, [("kb-005", 0.8), ("kb-011", 0.7), ("kb-012", 0.6)])
    result = r.retrieve("how much caffeine for a heart patient", force_ids=("kb-003",))
    ids = [e.id for e in result.entries]
    assert ids[0] == "kb-003" and len(ids) == 3
    assert result.best_similarity == 0.8


def test_vector_mode_keeps_vector_ranking():
    # Regression for the Q11 miss: vector #1 must stay in the top 3 in vector mode.
    r = _retriever("vector", [("kb-016", 0.7), ("kb-013", 0.6), ("kb-009", 0.5)])
    ids = [e.id for e in r.retrieve("one bottle was leaking and tasted sour").entries]
    assert ids == ["kb-016", "kb-013", "kb-009"]


def test_unknown_mode_rejected():
    with pytest.raises(ValueError):
        _retriever("bm25-only", [("kb-001", 0.9)])


def test_index_only_reembeds_changed_entries():
    store, calls = FakeStore(), []
    def embed(texts):
        calls.append(len(texts))
        return [[0.0]] * len(texts)
    entries = [KBEntry("kb-1", "t", "one"), KBEntry("kb-2", "t", "two")]
    sync_index(entries, store, embed)
    report = sync_index([entries[0], KBEntry("kb-2", "t", "two changed")], store, embed)
    assert calls == [2, 1] and report.embedded == ["kb-2"]
    report = sync_index([entries[0]], store, embed)
    assert report.deleted == ["kb-2"]


def test_cache_normalises_questions(tmp_path):
    cache = AnswerCache(tmp_path / "c.json")
    cache.put("How long does cold brew last?", "7 days")
    assert cache.get("how long does COLD BREW last") == "7 days"
    assert normalise("  Hi!!  there ") == "hi there"
    assert AnswerCache(tmp_path / "c.json").get("how long does cold brew last") == "7 days"
