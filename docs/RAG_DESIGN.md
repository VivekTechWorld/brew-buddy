# RAG design — Brew Buddy retrieval

## Goal

Send only the 3 most relevant KB entries to the LLM instead of the whole KB, without losing answer quality.

## Knowledge base

- One YAML file per entry in `kb/` with `id`, `topic`, `text`.
- **Chunk = one KB entry.** Entries are short (1–3 sentences), so splitting further would cut facts in half.
- 5 given entries (kb-001 … kb-005) + 15 of our own (brewing, storage, caffeine, products, offers, orders).

## Indexing (`scripts/build_index.py`)

1. Load all entries from `kb/`.
2. Compute a content hash per entry. Skip entries whose hash is unchanged in ChromaDB → **re-embed only what changed**.
3. Embed text with the Gemini embedding model (`RETRIEVAL_DOCUMENT` task type).
4. Upsert into ChromaDB collection `kb_entries` (persistent at `CHROMA_PATH`, cosine distance), metadata `{topic, hash}`.

We pass our own Gemini embeddings to Chroma (`embedding_function=None`), so documents and queries are
embedded by the same model. One-off indexing cost for 20 entries: 1,051 tokens ≈ ₹0.014.

## Query time (default mode: `vector`)

```
question ──► embed (RETRIEVAL_QUERY) ──► Chroma similarity search ──► top 3 entries
             + kb-003 forced first for medical questions
```

**Forced context:** if the question matches medical keywords, `kb-003` (health-safety) is always included.
Safety must not depend on retrieval luck.

**Weak retrieval signal:** the best similarity is passed to the router; below `min_vector_similarity`
the large model is used. On our data every question scored ≥ 0.56, so this rule did not fire —
off-topic and not-in-KB questions are handled by the prompt instead.

## Why not hybrid (BM25 + vector)?

Hybrid was the original design. We measured it (`scripts/retrieval_report.py`, hit@3 = all expected
KB ids in the top 3):

| Mode | Main set (12 Qs needing KB) | Held-out set (15 Qs) |
|---|---|---|
| BM25 only | 9/12 | 12/15 |
| **Vector only** | **12/12** | **15/15** |
| Hybrid (RRF, k=60, 5 candidates each) | 9/12 | 14/15 |

**Cause:** Reciprocal Rank Fusion rewards entries that appear in *both* lists. When the right entry is
#1 in vector search but outside BM25's top 5 — Hinglish words ("kitne din chalega") or a complaint
phrased differently from the policy text — entries that are mediocre in both lists outrank it.
Hybrid stays available as `retrieval.mode: hybrid`; with a much larger KB full of product codes and
SKUs, BM25's exact matching could matter again, and the report script would show it.

## Interfaces (for swapping later)

```python
class VectorStore(Protocol):
    def upsert(self, ids, documents, embeddings, metadatas) -> None: ...
    def query(self, embedding, top_k) -> list[tuple[str, float]]: ...

class ChromaVectorStore(VectorStore): ...   # current implementation
```

## Costs

| Item | When | Counted in results table? |
|---|---|---|
| KB embeddings | Once per KB change | Reported separately (one-off) |
| Query embedding | Every question that reaches retrieval | **Yes** (tokens via free countTokens call, outside the latency timer) |
