"""Embed the KB into ChromaDB. Re-run whenever kb/ changes (only changed entries are re-embedded).

Usage: python scripts/build_index.py
"""

from brewbuddy.indexer import sync_index
from brewbuddy.kb import load_entries
from brewbuddy.retrieval.vector_store import ChromaVectorStore
from common.config import model_name
from common.llm.gemini import GeminiClient
from common.pricing import cost_inr
from common.settings import get_settings


def main() -> None:
    llm = GeminiClient()
    model = model_name("embedding")
    entries = load_entries()
    store = ChromaVectorStore(get_settings().chroma_path)

    def embed_docs(texts: list[str]) -> list[list[float]]:
        return llm.embed(model=model, texts=texts, task_type="RETRIEVAL_DOCUMENT")

    report = sync_index(entries, store, embed_docs)
    print(f"Embedded: {len(report.embedded)}  Unchanged: {len(report.unchanged)}  "
          f"Deleted: {len(report.deleted)}  -> {store.count()} entries in ChromaDB")

    if report.embedded:
        by_id = {e.id: e for e in entries}
        try:
            tokens = sum(llm.count_tokens(model=model, text=by_id[i].text) for i in report.embedded)
        except Exception:  # some embedding models don't support countTokens
            tokens = sum(llm.count_tokens(model=model_name("small"), text=by_id[i].text)
                         for i in report.embedded)
        print(f"One-off indexing cost: {tokens} tokens = Rs {cost_inr(model, tokens, 0):.5f}")


if __name__ == "__main__":
    main()
