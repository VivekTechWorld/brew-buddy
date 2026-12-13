# CLAUDE.md — Project instructions for AI coding tools

This file tells the AI assistant (Claude Code) how this project is built and what rules to follow.
Read it fully before making changes.

## What this project is

Take-home assignment for a made-up D2C coffee brand, **Daily Brew**. Two parts:

- **Part B — Brew Buddy (mandatory):** a customer-support chatbot. Goal: make it **cheaper without
  making answers worse**, and **prove it with measured numbers** against the given `baseline.py`.
- **Part C — Support tool:** an internal Django web app for the support team to answer
  "Where is my order?" tickets (search, suggested replies, flags).

Part A is **not** in scope. Do not build it.

## Tech stack (decided — do not change without asking)

| Area | Choice |
|---|---|
| Language | Python 3.12 |
| LLM | Google Gemini via `google-genai` SDK. Small model for simple questions, large model for hard ones |
| Embeddings | Gemini embedding model |
| Retrieval | **Vector search** (default, `retrieval.mode: vector`). Hybrid BM25+vector (RRF) kept as a mode for comparison — it measured worse (hit@3 9/12 vs 12/12) |
| Vector store | **ChromaDB** (persistent, local folder `.chroma/`) — behind a `VectorStore` interface |
| Web app | **Django 5.2 LTS** (NOT 6.x: needs MySQL 8.4+, we run 8.0) + DRF + Django Admin + drf-spectacular |
| Database | **MySQL 8** (local install, **no Docker**, **no SQLite**) via `mysqlclient` |
| Tests | pytest (+ pytest-django) |
| Lint/format | ruff |

## Folder structure

```
baseline.py          Starter code from the brief. Only call_llm() is filled in. Do NOT refactor it.
kb/                  Knowledge base, one YAML file per entry (id, topic, text). ONLY entry files here —
                     baseline.py pastes every file in kb/ into the prompt.
eval/                questions.txt (15 Qs), expected.md (what a good answer contains), scores
config/              YAML config: models.yaml (model names + prices), routing.yaml (rules, thresholds, fixed replies)
common/              Shared code used by both parts: settings, LLM client, pricing, PII masking
brewbuddy/           Part B package: intents, retrieval (retriever, vector_store, bm25), router, prompts, cache, pipeline
scripts/             CLI entry points: build_index, run_optimized, compare, judge, check_models
support_tool/        Part C Django project (manage.py, core/ settings, orders/ and tickets/ apps,
                     assistant/ = web chat page over the Part B pipeline)
tests/               pytest tests
docs/                Architecture, API, security, guardrails, RAG, evaluation, privacy docs
ai-logs/             Exported AI session transcripts (raw)
```

## How to run (dev)

```bash
python -m venv .venv && .venv\Scripts\activate      # Windows
pip install -e ".[dev]"                               # installs common/ + brewbuddy/ as packages
copy .env.example .env                                # then fill in keys + MySQL password

# Part B
python scripts/build_index.py        # embed KB into ChromaDB (re-run when kb/ changes)
python scripts/check_models.py      # verify model names in config/models.yaml
python baseline.py                   # -> results_baseline.json (path kept as in the starter code)
python scripts/run_optimized.py      # -> results_optimized.json
python scripts/compare.py            # -> prints the README results table

# Part C
cd support_tool
python create_db.py                  # creates MYSQL_DATABASE if missing
python manage.py migrate
python manage.py generate_data       # grows orders.csv to ~1000 rows (seeded, reproducible)
python manage.py load_data           # CSV -> MySQL
python manage.py runserver
```

## Rules / conventions

1. **Never commit secrets.** Keys and DB passwords only in `.env`. Keep `.env.example` updated
   whenever a new env var is added.
2. **Never send customer PII to the LLM.** No phone numbers, names, AWBs or pincodes in any prompt.
   The "Polish with AI" feature polishes a template with placeholders, then fills values locally.
   Mask phone numbers in logs with `common.pii.mask_phone`.
3. **Token counts must come from the API response** (`usage_metadata`), never estimated.
   Embedding calls also count toward cost. Cost formula lives in `common/pricing.py` only.
4. **Model names and prices live in `config/models.yaml`**, not in code.
5. **Keep `baseline.py` as given.** Only `call_llm()` is implemented. The optimized version is a
   separate pipeline in `brewbuddy/` so the comparison is fair (same questions, same KB, same scoring).
6. **Django layering:** views/API only handle HTTP → `services.py` holds business logic →
   models/ORM for data. No business logic in views or templates. No raw SQL unless justified.
7. **Order status timeline:** `created_at < shipped_at < delivered_at`.
   `packed` = no shipped_at. `shipped` = shipped_at set, delivered_at null.
   `delivered` = both set. `returned` = RTO (shipped_at set, delivered_at null).
8. **"Today" for flags comes from `AS_OF_DATE`** in `.env` (reproducible results), never `datetime.now()`
   directly in business logic.
9. Medical questions (pregnancy, heart, BP, medication…) must never get medical advice — always
   point to a doctor (KB kb-003). This is tested.
10. Prefer small, readable functions with type hints. Every new behaviour gets a pytest test.
11. Do not add new dependencies without stating why. Do not add Docker, SQLite, or a frontend
    framework (React etc.) — the UI is Django templates + vanilla JS.
12. Keep docs in `docs/` in sync when the design changes. Do not write filler.
13. Eval discipline: `eval/holdout_*` is never used to tune rules, thresholds or prompts. Record the
    model that actually answered (`served_model`) — Gemini silently redirects deprecated models.
14. The free tier allows ~20 requests/day for Flash models: run evals with the resumable scripts
    (`scripts/run_baseline.py`, `scripts/run_optimized.py`), never with ad-hoc loops.

## What NOT to do

- Don't hardcode API keys, model names, prices or dates.
- Don't fake or estimate numbers in the results table.
- Don't let Brew Buddy look up orders — order questions are handed over to support (kb-004).
- Don't run destructive DB commands (drop/flush) without asking.
