"""Builds the README results table: baseline vs optimized.

Good answers come from YOUR hand scores in eval/scores_<set>.csv (good/bad per question).
Everything else is computed from the result JSON files. Prints markdown you can paste.

Usage:
  python scripts/compare.py
  python scripts/compare.py --set holdout
  python scripts/compare.py --optimized results_optimized_v1.json
"""

import argparse
import csv
import json
from collections import Counter
from statistics import mean, median

from _resume import EVAL_DIR, EVAL_SETS, load_questions, results_path
from common.config import model_name, models_config
from common.pricing import cost_inr
from common.settings import ROOT_DIR


def load(path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def baseline_cost(r: dict) -> float:
    return cost_inr(r.get("model") or model_name("large"), r["input_tokens"], r["output_tokens"])


def load_scores(eval_set: str) -> dict[str, dict[str, str]]:
    """question number -> {'baseline': 'good'|'bad'|'', 'optimized': ...}"""
    path = EVAL_DIR / f"scores_{eval_set}.csv"
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {row["q"]: row for row in csv.DictReader(f)}


def good_count(scores: dict, kind: str, n: int) -> str:
    marks = [scores.get(str(i), {}).get(kind, "").strip().lower() for i in range(1, n + 1)]
    if not any(marks):
        return "not scored yet"
    unscored = sum(1 for m in marks if m not in ("good", "bad"))
    good = sum(1 for m in marks if m == "good")
    return f"{good}/{n}" + (f" ({unscored} unscored)" if unscored else "")


def row(name: str, rs: list[dict], costs: list[float], good: str) -> str:
    return (f"| {name} | {mean(r['input_tokens'] for r in rs):,.0f} | "
            f"{mean(r['output_tokens'] for r in rs):,.0f} | {mean(costs) * 1000:,.2f} | "
            f"{mean(r['latency_s'] for r in rs):.2f} | {median(r['latency_s'] for r in rs):.2f} | "
            f"{good} |")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="main", choices=EVAL_SETS)
    parser.add_argument("--optimized", default=None,
                        help="optimized results file to use (default: results_optimized[_set].json)")
    args = parser.parse_args()

    n = len(load_questions(args.set))
    base = load(results_path("baseline", args.set))
    opt = load(ROOT_DIR / args.optimized if args.optimized
               else results_path("optimized", args.set))
    scores = load_scores(args.set)

    print(f"## Results ({args.set} set, {n} questions)\n")
    print("| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) "
          "| Avg latency (s) | Median latency (s) | Good answers |")
    print("|---|---|---|---|---|---|---|")
    if base:
        print(row("Baseline", base, [baseline_cost(r) for r in base],
                  good_count(scores, "baseline", n)))
    if opt:
        print(row("Mine", opt, [r["cost_inr"] for r in opt], good_count(scores, "optimized", n)))

    print("\nLatency includes free-tier queueing and retries (503 'high demand'), so the median is "
          "the fairer comparison; the average is what the brief asks for.")
    for label, rs in (("baseline", base), ("optimized", opt)):
        if rs and len(rs) != n:
            print(f"\nWARNING: {label} has {len(rs)}/{n} answers — run is incomplete.")
    if base and any(r.get("model") not in (None, model_name("large")) for r in base):
        print("\nWARNING: baseline was run with a different large model than config/models.yaml.")
    redirected = {(r.get("model"), r.get("served_model")) for r in base + opt
                  if r.get("served_model") and r.get("model")
                  and not str(r["served_model"]).startswith(str(r["model"]))}
    for asked, served in sorted(redirected):
        print(f"\nWARNING: asked for {asked} but {served} answered — price/quota may differ.")

    if opt:
        routes = Counter(r["route"] for r in opt)
        llm = [r for r in opt if r["route"].startswith("llm")]
        print(f"\nOptimized route mix: {dict(routes)}")
        if llm and base:
            print(f"Cost per 1,000 for LLM-answered questions only: "
                  f"₹{mean(r['cost_inr'] for r in llm) * 1000:,.2f} "
                  f"(baseline ₹{mean(baseline_cost(r) for r in base) * 1000:,.2f})")
        print(f"Avg embedding tokens per question (included in input): "
              f"{mean(r['embed_tokens'] for r in opt):.1f}")
        print(f"Avg thinking tokens (included in output): "
              f"{mean(r['thinking_tokens'] for r in opt):.1f}")

    cfg = models_config()
    print("\nCost formula: cost_inr = (input_tokens × input_price + output_tokens × output_price)"
          f" / 1,000,000 × {cfg['usd_to_inr']} (USD→INR). Prices (USD per 1M tokens, "
          f"checked {cfg['prices_verified_on']}):")
    for role, m in cfg["models"].items():
        print(f"  {role:<10} {m['name']:<24} in ${m['input_per_m']}  out ${m['output_per_m']}")


if __name__ == "__main__":
    main()
