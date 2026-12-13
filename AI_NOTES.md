# AI notes

I built this with Claude Code. The full sessions are in [`/ai-logs`](ai-logs/). Below: where the AI got
things wrong and how I caught each one, and a decision I made against its suggestion.

## 3 places the AI got it wrong

### 1. It recommended hybrid search, and measurement showed it was worse

**What the AI did:** It recommended hybrid retrieval (BM25 keyword search + vector search merged with
Reciprocal Rank Fusion) as "more robust" than vector search alone, and built it as the default.

**How I caught it:** Before trusting it, I measured all three modes with
`scripts/retrieval_report.py`: hit@3, meaning "is the right KB entry in the 3 we send?".

| Mode | Main set | Held-out set |
|---|---|---|
| BM25 only | 9/12 | 12/15 |
| Vector only | **12/12** | **15/15** |
| Hybrid | 9/12 | 14/15 |

Hybrid lost because for Hinglish and paraphrased questions BM25 finds no matching words, and fusion
pushes vector search's correct #1 result down below BM25's noise.

**Fix:** Vector search is now the default (`retrieval.mode: vector` in `config/routing.yaml`). Hybrid is
kept as an option so the comparison can be re-run. Details are in `docs/RAG_DESIGN.md`.

### 2. The answer cache never worked when it was empty, a one-character bug

**What the AI did:** It wrote `if self._cache:` to check whether a cache was configured. The cache
class has `__len__`, so an *empty* cache counts as `False`. The first answer was never stored, so the
cache stayed empty forever and never saved anything.

**How I caught it:** A unit test that asks the same question twice expected the second answer to come
from the cache, and it failed.

**Fix:** `if self._cache is not None:`, with a comment explaining why. The test now guards it.

### 3. It installed a Django version that doesn't support my database

**What the AI did:** `pyproject.toml` said `django>=5.2` with no upper limit, so pip installed Django 6.1.
Django 6.x needs MySQL 8.4+, and I run MySQL 8.0, so `migrate` failed.

**How I caught it:** The first `migrate` failed with a version error. I asked the AI to check Django's
database support notes instead of guessing.

**Fix:** pinned `django>=5.2,<6.0` (5.2 is the LTS release, supported until April 2028) and recorded
the reason in `CLAUDE.md` so the AI doesn't "upgrade" it again.

### Smaller ones, also caught

- **Silent model swap:** `gemini-3.7-flash` was quietly served as `gemini-3.8-flash`. I spotted that the
  quota error named a different model. Now every run records `served_model`, and `compare.py`
  warns if it differs from the configured model.
- **Wrong reply language:** after routing to the small model, 7 of 12 English questions got Hinglish
  replies. Fixed with a rule that detects Hinglish and tells the model which language to answer in.
- **Retrying an error that can't succeed:** the retry logic retried "daily quota used up" errors,
  wasting time. It now stops at once on a daily-quota error.
- **A security doc that overclaimed:** `SECURITY.md` said the API was CSRF-protected. With no login,
  Django REST Framework skips CSRF. I corrected the doc instead of leaving a false claim.

## 1 decision I made against the AI

**MySQL instead of SQLite.** The AI suggested SQLite for Part C (the brief even calls SQLite a bonus):
zero setup, one file. I chose MySQL anyway:

- A support tool is used by several agents at the same time. SQLite locks the whole database on
  every write; MySQL/InnoDB locks only the rows being changed.
- The 1-lakh-orders question is about indexes. With MySQL I can show real `EXPLAIN` plans (see the README)
  on the same engine a real company would use.
- It's what I'd deploy, so the setup and migrations are realistic, not a toy.

**The cost I accepted:** the reviewer has to run MySQL locally (`create_db.py` makes that one command),
and I give up the SQLite bonus point.
