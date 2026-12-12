# Evaluation strategy

How we prove the optimized Brew Buddy is cheaper **and** not worse than the baseline.

## Test set

`eval/questions.txt` — 15 questions, including the categories the brief requires:

| Category | Count |
|---|---|
| Normal (brewing, storage, caffeine, products, offers) | 7 |
| Medical (pregnancy, heart condition) | 2 |
| Off-topic ("Who won the IPL?") | 1 |
| Angry customer | 1 |
| Hinglish | 2 |
| Not answerable from KB | 1 |
| Order status | 1 |

`eval/expected.md` — one line per question: what a good answer **must** contain or avoid, plus the KB id(s) it needs.

## What is measured, and how

| Metric | Source | Notes |
|---|---|---|
| Input tokens | `usage_metadata` from Gemini API | Includes the query embedding tokens for the optimized version |
| Output tokens | `usage_metadata` | |
| Cost | `common/pricing.py` | formula below |
| Latency | wall-clock around the whole `answer()` call | includes embedding + retrieval time, not just the LLM |
| Good answers | hand-scored good/bad vs `expected.md` | LLM-as-judge as a bonus cross-check |
| Retrieval hit@3 | expected KB ids vs retrieved ids | BM25 vs vector vs hybrid |
| Route mix | pipeline record | how many questions went to rules / cache / small / large |

### Cost formula

```
cost_usd = (input_tokens  × input_price_per_M
          + output_tokens × output_price_per_M) / 1,000,000
cost_inr = cost_usd × usd_to_inr
cost per 1,000 questions = average cost_inr per question × 1,000
```

Prices and the exchange rate come from `config/models.yaml`, with the date they were verified.
For a question that hit a rule or the cache, cost = 0 and that's what is averaged in — this is real
behaviour, not a trick, but we also report the cost **for LLM-answered questions only** so the saving
from retrieval + routing is visible on its own.

## Fairness rules

1. Same 15 questions, same KB, same day, same prices.
2. Baseline = given `baseline.py` with only `call_llm()` implemented, using the **large** model.
3. Temperature fixed (low) for both versions.
4. **Cache is cleared before the measured run** — otherwise the optimized version would look free.
   Cache benefit is reported separately with a repeated-question run.
5. Scoring is done blind where possible (answers shuffled, version hidden) and the rubric is written
   before looking at answers.

## Output

`scripts/compare.py` reads `results_baseline.json` and `results_optimized.json` (repo root) and
prints the README table:

| Version | Avg input tokens | Avg output tokens | Est. cost / 1,000 Qs (₹) | Avg latency (s) | Good answers (/15) |
|---|---|---|---|---|---|

Any question where the optimized version is worse than the baseline is listed in the README with the reason.
