"""Resumable runner for the UNCHANGED baseline.py (free-tier friendly).

Uses baseline.answer() exactly as given, but saves after every question and can continue
after a quota/network stop. Adds one field, "model", so compare.py prices it correctly even if
config/models.yaml changes later.

Usage:
  python scripts/run_baseline.py                  # main set -> results_baseline.json
  python scripts/run_baseline.py --set holdout    # -> results_baseline_holdout.json
  python scripts/run_baseline.py --fresh          # start again from question 1
  python scripts/run_baseline.py --sleep 10       # seconds between calls (per-minute limit)
"""

import argparse
import os
import sys
import time

from _resume import EVAL_SETS, load_done, load_questions, results_path, save
from common.config import model_name
from common.llm.gemini import QuotaExhaustedError
from common.settings import ROOT_DIR

os.chdir(ROOT_DIR)                 # baseline.py uses relative paths (kb/*)
sys.path.insert(0, str(ROOT_DIR))
import baseline  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="main", choices=EVAL_SETS)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument("--sleep", type=float, default=6.0)
    args = parser.parse_args()

    out = results_path("baseline", args.set)
    questions = load_questions(args.set)
    done = {} if args.fresh else load_done(out)
    todo = [q for q in questions if q not in done]
    print(f"[{args.set}] {len(done)} already done, {len(todo)} to go")

    for n, q in enumerate(todo, 1):
        try:
            r = baseline.answer(q)
        except QuotaExhaustedError as e:
            save(out, questions, done)
            print(f"\nSTOPPED: {e}\nSaved {len(done)}/{len(questions)}. Re-run later to continue.")
            sys.exit(1)
        except Exception as e:  # network drop, server error after retries, ...
            save(out, questions, done)
            print(f"\nSTOPPED on {type(e).__name__}: {e}\n"
                  f"Saved {len(done)}/{len(questions)}. Check your connection and re-run to continue.")
            sys.exit(1)
        r["model"] = model_name("large")
        r["served_model"] = getattr(baseline.call_llm, "served_model", None)
        done[q] = r
        save(out, questions, done)
        print(f"{len(done):>2}/{len(questions)}  in={r['input_tokens']} out={r['output_tokens']} "
              f"{r['latency_s']}s  {q[:50]}")
        if n < len(todo):
            time.sleep(args.sleep)   # outside the timed answer() call, so latency is unaffected

    print(f"done: {len(done)} questions -> {out.name}")


if __name__ == "__main__":
    main()
