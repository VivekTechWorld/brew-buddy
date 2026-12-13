"""Retrieval quality: BM25-only vs vector-only vs hybrid, using the KB ids in the rubric.

hit@3 = ALL expected KB ids are in the top 3 that would be sent to the LLM
(medical questions get kb-003 forced in, exactly like the pipeline).
Also prints the rank of each expected id in each full ranking, to explain misses.
Cost: one embedding call per question (no LLM calls).

Usage:
  python scripts/retrieval_report.py                 # main set
  python scripts/retrieval_report.py --set holdout
"""

import argparse

from _resume import EVAL_SETS, load_questions, load_rubric
from brewbuddy.intents import detect
from brewbuddy.kb import load_entries
from brewbuddy.pipeline import MEDICAL_KB_ID
from brewbuddy.retrieval.bm25 import BM25Retriever
from brewbuddy.retrieval.retriever import rrf_merge
from brewbuddy.retrieval.vector_store import ChromaVectorStore
from common.config import load_yaml, model_name
from common.llm.gemini import GeminiClient
from common.settings import get_settings


def rank(ids: list[str], target: str) -> str:
    return str(ids.index(target) + 1) if target in ids else "-"


def top(ids: list[str], force: tuple[str, ...], n: int) -> list[str]:
    return list(dict.fromkeys([*force, *ids]))[: max(n, len(force))]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="main", choices=EVAL_SETS)
    args = parser.parse_args()

    cfg = load_yaml("routing.yaml")["retrieval"]
    top_k, cand, k = cfg["top_k"], cfg["candidates_per_retriever"], cfg["rrf_k"]
    entries = load_entries()
    bm25 = BM25Retriever(entries)
    store = ChromaVectorStore(get_settings().chroma_path)
    llm = GeminiClient()
    rubric = load_rubric(args.set)

    hits = {"bm25": 0, "vector": 0, "hybrid": 0}
    scored = 0
    print(f"[{args.set}] pipeline mode = {cfg['mode']}\n")
    print(f"{'Q':<4}{'expected':<16}{'bm25':<8}{'vector':<8}{'vector top-3':<32}{'hybrid':<7}vector")
    for i, q in enumerate(load_questions(args.set), 1):
        exp = rubric.get(i, {}).get("kb_ids", [])
        intent = detect(q)
        if not exp or intent.is_order_status:   # no KB needed / answered by rule
            continue
        scored += 1
        bm25_all = [d for d, _ in bm25.search(q, len(entries))]
        emb = llm.embed(model=model_name("embedding"), texts=[q], task_type="RETRIEVAL_QUERY")[0]
        vec_all = [d for d, _ in store.query(emb, len(entries))]

        force = (MEDICAL_KB_ID,) if intent.is_medical else ()
        results = {
            "bm25": top(bm25_all, force, top_k),
            "vector": top(vec_all, force, top_k),
            "hybrid": top(rrf_merge([bm25_all[:cand], vec_all[:cand]], k), force, top_k),
        }
        ok = {name: all(e in ids for e in exp) for name, ids in results.items()}
        for name in hits:
            hits[name] += ok[name]
        print(f"Q{i:<3}{','.join(exp):<16}"
              f"{','.join(rank(bm25_all, e) for e in exp):<8}"
              f"{','.join(rank(vec_all, e) for e in exp):<8}"
              f"{str(results['vector']):<32}"
              f"{'OK' if ok['hybrid'] else 'MISS':<7}{'OK' if ok['vector'] else 'MISS'}")

    print(f"\nhit@{top_k} over {scored} questions that need the KB:")
    for name, h in hits.items():
        print(f"  {name:<7} {h}/{scored}")


if __name__ == "__main__":
    main()
