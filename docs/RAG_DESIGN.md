# RAG design — Brew Buddy retrieval

> Status: design. Numbers in this file are filled in after the eval runs.

## Goal

Send only the 2–3 most relevant KB entries to the LLM instead of the whole KB, without losing answer quality.

## Knowledge base

- One YAML file per entry in `kb/` with `id`, `topic`, `text`.
- **Chunk = one KB entry.** Entries are short (1–3 sentences), so splitting further would cut facts in half.
- 5 given entries (kb-001 … kb-005) + 10–15 of our own (brewing, storage, caffeine, products, offers, orders).

## Indexing (`scripts/build_index.py`)

1. Load all entries from `kb/`.
2. Compute a content hash per entry. Skip entries whose hash is unchanged in ChromaDB → **re-embed only what changed**.
3. Embed text with the Gemini embedding model using the document task type.
4. Upsert into ChromaDB collection `kb_entries` (persistent at `CHROMA_PATH`), with metadata `{topic, hash}`.

We pass our own Gemini embeddings to Chroma (Chroma's default local embedding model is not used),
so documents and queries are embedded by the same model.

## Query time

```
question ──► BM25 over tokenised KB ──► ranked list A
         └─► embed question (query task type) ──► Chroma similarity search ──► ranked list B
A + B ──► Reciprocal Rank Fusion ──► top 3 entries
```

**Reciprocal Rank Fusion:** `score(doc) = Σ 1 / (k + rank_in_list)`, with `k = 60`.
It only uses ranks, so BM25 scores and cosine similarities (different scales) don't need normalising.

**Forced context:** if the question matches medical keywords, `kb-003` (health-safety) is always included,
even if it didn't rank in the top 3. Safety must not depend on retrieval luck.

**Weak retrieval signal:** if the best vector similarity is below a threshold (in `config/routing.yaml`),
the router treats the question as hard / possibly unanswerable and sends it to the large model, which
is better at saying "I'm not sure".

## Interfaces (for swapping later)

```python
class VectorStore(Protocol):
    def upsert(self, ids, texts, embeddings, metadatas) -> None: ...
    def query(self, embedding, top_k) -> list[tuple[str, float]]: ...

class ChromaVectorStore(VectorStore): ...   # current implementation
```

## Costs

| Item | When | Counted in results table? |
|---|---|---|
| KB embeddings | Once per KB change | Reported separately (one-off) |
| Query embedding | Every question that reaches retrieval | **Yes** |
| BM25 | Every question | Free (local) |

## Evaluation of retrieval

`eval/expected.md` lists which KB id(s) each question needs. We report **hit@3**
(did the right entry make the top 3) for BM25-only, vector-only and hybrid. See `EVALUATION_STRATEGY.md`.
