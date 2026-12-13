"""Print baseline vs optimized answers side by side, with the rubric, for hand scoring.
Optimized-only if the baseline wasn't run for that set.

Usage:
  python scripts/show_answers.py
  python scripts/show_answers.py --set holdout
"""

import argparse
import json

from _resume import EVAL_SETS, load_questions, load_rubric, results_path


def load(path):
    if not path.exists():
        return {}
    return {r["question"]: r for r in json.loads(path.read_text(encoding="utf-8"))}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", default="main", choices=EVAL_SETS)
    args = parser.parse_args()

    base = load(results_path("baseline", args.set))
    opt = load(results_path("optimized", args.set))
    rubric = load_rubric(args.set)
    for i, q in enumerate(load_questions(args.set), 1):
        r = rubric.get(i, {})
        print(f"\n{'=' * 100}\nQ{i}: {q}")
        print(f"EXPECTED  MUST: {r.get('must')}  |  MUST NOT: {r.get('must_not')}  |  KB: {r.get('kb_ids')}")
        if q in base:
            print(f"\n[BASELINE]  {base[q]['answer']}")
        if q in opt:
            o = opt[q]
            print(f"\n[OPTIMIZED {o['route']} | retrieved {o['retrieved_ids']}]  {o['answer']}")


if __name__ == "__main__":
    main()
