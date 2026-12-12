# Daily Brew — Brew Buddy + "Where is my order?" tool

Take-home assignment: **Part B** (make the Brew Buddy assistant cheaper without making it worse) and
**Part C** (internal support tool for "Where is my order?" tickets).

> 🚧 Work in progress. Sections marked _TBD_ are filled in as the project is built.

## Quick start (< 5 minutes)

Prerequisites: Python 3.11+, MySQL 8 running locally, a Gemini API key.

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env            # fill in GEMINI_API_KEY and MYSQL_PASSWORD
```

_TBD: Part B and Part C run commands._

## Part B — Results

_TBD: baseline vs optimized table, cost formula, per-question scoring._

## Part C — Support tool

_TBD: features, screenshots, the 1-lakh-orders answer._

## Bonus — Dubai launch

_TBD._

## What I'd do with another week

_TBD._

## Docs

- [Architecture](docs/ARCHITECTURE.md) · [RAG design](docs/RAG_DESIGN.md) · [Evaluation](docs/EVALUATION_STRATEGY.md)
- [AI guardrails](docs/AI_GUARDRAILS.md) · [Security](docs/SECURITY.md) · [Data privacy](docs/DATA_PRIVACY.md) · [API](docs/API_DOCUMENTATION.md)
- [AI_NOTES.md](AI_NOTES.md) — where the AI got things wrong and how I caught it
- [CLAUDE.md](CLAUDE.md) — instructions given to the AI coding tool
