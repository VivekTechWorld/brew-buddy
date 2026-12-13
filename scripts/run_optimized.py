"""Run the optimized Brew Buddy on eval/questions.txt -> results_optimized.json

Resumable (free-tier friendly): saves after every question; re-run to continue.
The answer cache is cleared on a fresh start, so the measured run gets no free cache hits.

Usage:
  python scripts/run_optimized.py              # continue where it stopped (fresh if no results yet)
  python scripts/run_optimized.py --fresh      # clear results + cache, start from question 1
  python scripts/run_optimized.py --sleep 10   # seconds between calls (per-minute limit)
  python scripts/run_optimized.py --repeat --out results_cache_demo.json
                                               # second pass with a warm cache (cache demo)
"""

import argparse
import sys
import time
from collections import Counter

from _resume import load_done, load_questions, save
from brewbuddy.cache import AnswerCache
from brewbuddy.pipeline import BrewBuddy
from common.settings import ROOT_DIR

CACHE_PATH = ROOT_DIR / ".cache" / "answers.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--repeat", action="store_true", help="keep the warm cache")
    parser.add_argument("--sleep", type=float, default=6.0)
    parser.add_argument("--out", default="results_optimized.json")
    args = parser.parse_args()

    out = ROOT_DIR / args.out
    questions = load_questions()
    done = {} if args.fresh else load_done(out)
    cache = AnswerCache(CACHE_PATH)
    if not done and not args.repeat:
        cache.clear()  # fair measured run: no answers carried over from earlier runs

    bot = BrewBuddy.from_config(cache=cache)
    todo = [q for q in questions if q not in done]
    print(f"{len(done)} already done, {len(todo)} to go")

    for n, q in enumerate(todo, 1):
        r = bot.answer(q)
        if r["route"] == "fallback:error":
            # An infrastructure failure (e.g. quota), not an answer to score. Don't save it.
            save(out, questions, done)
            print(f"\nSTOPPED on an API error at: {q!r} (see log above). "
                  f"Saved {len(done)}/{len(questions)}. Re-run later to continue.")
            sys.exit(1)
        done[q] = r
        save(out, questions, done)
        print(f"{len(done):>2}. {r['route']:<18} {r['reason']:<15} sim={r['best_similarity']}  "
              f"{r['retrieved_ids']}  {q[:45]}")
        if n < len(todo) and r["route"].startswith("llm"):
            time.sleep(args.sleep)  # outside answer(), so latency is unaffected

    print("\nRoutes:", dict(Counter(r["route"] for r in done.values())))
    print(f"done: {len(done)} questions -> {out.name}")


if __name__ == "__main__":
    main()
