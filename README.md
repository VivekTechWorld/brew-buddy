# Daily Brew — Brew Buddy + "Where is my order?" tool

Take-home assignment for a made-up D2C coffee brand, **Daily Brew**:

- **Part B — Brew Buddy (mandatory):** make the AI customer assistant cheaper without making answers
  worse, and prove it with measured numbers against the given `baseline.py`.
- **Part C — Support tool:** an internal Django + MySQL web app for "Where is my order?" tickets:
  search, suggested replies (editable, optional AI polish), and flags.
- The same web app has a **Brew Buddy chat page** (`/chat/`) so you can talk to the Part B assistant in a
  browser. Under each answer it shows how the answer was made (rule / cache / small / large model),
  the tokens and the ₹ cost.

> 🚧 Part B results table is filled in after the final evaluation run (see [Part B](#part-b--brew-buddy-cheaper-and-better)).

## Quick start (< 5 minutes)

**Prerequisites:** Python 3.11+, MySQL 8.0+ running locally, a Gemini API key
([get one free](https://aistudio.google.com/apikey)).

```bash
python -m venv .venv
.venv\Scripts\activate                 # macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
copy .env.example .env                 # macOS/Linux: cp .env.example .env
# edit .env: GEMINI_API_KEY and MYSQL_PASSWORD
```

### Part B — Brew Buddy

```bash
python scripts/check_models.py         # confirms the model names in config/models.yaml exist
python scripts/build_index.py          # embeds the 20 KB entries into ChromaDB (one-off, ~₹0.01)
python scripts/run_baseline.py         # starter baseline.py on 15 questions -> results_baseline.json
python scripts/run_optimized.py        # optimized pipeline -> results_optimized.json
python scripts/show_answers.py         # both answers side by side with the rubric, for scoring
python scripts/compare.py              # prints the results table below
```

The run scripts save after every question and resume where they stopped, because the Gemini free
tier allows only ~20 requests/day for Flash models. `python baseline.py` (the unchanged starter) also works.

### Part C — Support tool

```bash
cd support_tool
python create_db.py                    # creates the MySQL database named in .env (daily_brew)
python manage.py migrate
python manage.py generate_data         # data/orders.csv (1,000 rows) + data/tickets.csv (150)
python manage.py load_data             # CSV -> MySQL
python manage.py runserver             # http://127.0.0.1:8000
```

| Page | What it does |
|---|---|
| `/` | Search by phone, order ID or AWB → all of that customer's orders, newest first |
| `/tickets/` | Open tickets, each with the latest order, a suggested reply (editable), ✨ Polish with AI, Send |
| `/flags/` | Orders shipped > 7 days ago and not delivered; customers with > 1 open ticket |
| `/chat/` | **Brew Buddy** (Part B): chat with the assistant; each answer shows route, tokens, cost |
| `/api/docs/` | Swagger UI for the JSON API ([docs/API_DOCUMENTATION.md](docs/API_DOCUMENTATION.md)) |
| `/admin/` | Django admin (run `python manage.py createsuperuser` first) |

### Tests

```bash
pytest          # 120 tests: Part B (no API calls, fake LLM) + Part C (uses a temporary MySQL test DB)
```

---

## Part B — Brew Buddy: cheaper and better

_Results table, cost formula and per-question scoring: TBD after the final run._

What the optimized pipeline does, in order (details in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)):

1. **Rules first:** order-status questions get a fixed hand-over reply — no LLM call (kb-004).
2. **Answer cache** for repeated questions (cleared before the measured run, so it gets no free wins).
3. **Retrieval:** only the 3 most relevant KB entries are sent, not the whole KB. Medical questions
   always include the "consult your doctor" entry (kb-003).
4. **Model routing:** medical / angry / weak-match questions → large model; everything else → small model.

**Retrieval was chosen by measurement, not assumption.** We planned hybrid BM25 + vector search, then
measured it ([docs/RAG_DESIGN.md](docs/RAG_DESIGN.md)):

| Retrieval mode | Main set (hit@3) | Held-out set (hit@3) |
|---|---|---|
| BM25 only | 9/12 | 12/15 |
| **Vector only (used)** | **12/12** | **15/15** |
| Hybrid (BM25 + vector, RRF) | 9/12 | 14/15 |

---

## Part C — "Where is my order?" tool

**Data.** `generate_data` keeps the brief's 4 orders and 2 tickets exactly and grows them to 1,000
orders / 150 tickets with a fixed seed (same data every run). We added `shipped_at` and
`delivered_at` so statuses have a consistent timeline (`created < shipped < delivered`; "returned"
= shipped but never delivered). Products and prices match the knowledge base.

**How each requirement is met**

| Requirement | Implementation |
|---|---|
| Search by phone / order ID / AWB, all orders newest first | `orders/services.py: search()` detects the input type (accepts `+91`, spaces, lowercase) and does one indexed lookup |
| Suggested reply per open ticket, editable | `tickets/replies.py` has one template per situation: packed, shipped, **shipped but delayed**, delivered, returned, no order found. Shown in an editable box; Send stores the final text in `TicketReply` (audit) |
| Flag: shipped > 7 days ago, not delivered | `stuck_shipments()`; "today" = `AS_OF_DATE` in `.env` so results are reproducible |
| Flag: customer with > 1 open ticket | `repeat_customer_phones()`, a `GROUP BY … HAVING COUNT(*) > 1` on open tickets |
| Polish with AI (extra) | Sends **only the template with placeholders** like `{first_name}` to the small Gemini model — no customer data. If the model drops or invents a placeholder, the original is kept. A human always clicks Send |

Example from the brief's data: **T501** (Asha, "where is my order??") → latest order DB10233 is
*packed* → packed reply, plus a flag that her older order **DB10231 is stuck** (shipped 21 Nov, not
delivered). **T502** (Meera, "refund please") → DB10234 *returned* → refund reply with ₹540 and 7–10 days.

### If we had 1 lakh orders, would search still be fast?

**Yes.** Every search is a single lookup on a database index, so the time grows with the *logarithm*
of the number of orders, not with the number itself. Going from 1,000 to 1,00,000 orders adds about
one extra step to each lookup, not 100× the work.

**The indexes we use (MySQL / InnoDB, all B+tree):**

| Search / flag | Index | Why this one |
|---|---|---|
| By order ID | `PRIMARY KEY (order_id)` | Unique, so it's a direct jump to one row |
| By AWB | `UNIQUE (awb)` | Same: one row. NULLs allowed for orders not shipped yet |
| By phone, newest first | `(customer_phone, created_at DESC)` | One index both **finds** the customer's orders and returns them **already sorted** newest first, so MySQL never sorts. Cost depends on how many orders *that customer* has (a handful), not on the table size |
| Stuck shipments | `(status, shipped_at)` | Equality on `status`, then a range on `shipped_at`: reads only shipped orders older than the cutoff instead of every order |
| > 1 open ticket | `(status, customer_phone)` on tickets | Filter `status='open'`, then group by customer, answered from the index alone |

**Why a B-tree index.** A B+tree keeps keys sorted in wide pages. With 1 lakh rows the tree is
about 3 levels deep, so a lookup reads ~3–4 pages. Without an index, MySQL would scan all 1 lakh rows
for every search, and that cost grows linearly. Because the tree is sorted, it also handles
"newest first" ordering and date ranges, which a hash index can't.

**Why not just a Python dictionary?** A dict keyed by phone or AWB is O(1), but it lives in one
process's memory. It has to be rebuilt on every restart, isn't shared between server workers, and
goes stale as soon as an order changes. A database index is updated automatically on every insert
and update, and every worker uses the same one.

**Evidence.** `EXPLAIN` on our 1,000-order database shows each query uses its index. These plan types
don't depend on table size, so they stay the same at 1 lakh rows:

| Query | MySQL plan |
|---|---|
| Phone, newest first | `ref` on `order_customer_recent_idx`, no filesort |
| Order ID | `const` on `PRIMARY` |
| AWB | `const` on `awb` |
| Stuck shipments | `range` on `order_status_shipped_idx` |
| Repeat customers | `ref` on `ticket_status_customer_idx`, "Using index" (index only) |

We did not run a 1-lakh benchmark; the answer above is based on how the indexes work plus these
query plans.

**What we'd add beyond that (10 lakh+ orders, many agents):** paginate the order list for customers
with very many orders, move old orders to an archive table or partition by `created_at`, and add a
read replica for search traffic.

---

## Bonus — Dubai launch

Add a **market** layer instead of copying the project. One file per country, `config/markets/in.yaml` and
`config/markets/ae.yaml`, holds what differs: currency (₹ / AED), delivery times, shipping and COD rules,
languages (`en` / `en, ar`), support hours and the "stuck shipment" threshold. KB entries that are the
same everywhere (brewing, caffeine, medical) stay as they are; entries that differ (prices, delivery,
offers) get a `market:` field, and retrieval filters on it (ChromaDB supports metadata filters), so an
Indian customer never sees AED prices. The system prompt takes the reply-language rule from the market
(Arabic detection works like our Hinglish rule), and the eval gets an `eval/questions_ae.txt` set
scored the same way. In the support tool, `orders` and `tickets` get a `market` column and the reply
templates get an Arabic version. Model names and prices stay in `config/models.yaml`, shared by both.

## What I'd do with another week

1. **Bigger, harder eval.** 15 + 15 questions are enough to spot big problems, not small ones. I'd go to
   ~100 real customer questions and add an LLM-as-judge (scored against `expected.md`), checked
   against my hand scores before trusting it.
2. **Semantic cache.** Today's cache only matches the same wording. Matching on embedding similarity
   would also catch paraphrases ("how long is cold brew good for" ≈ "how long does cold brew last").
3. **Let Brew Buddy hand over properly.** For order questions it now asks for the order number. Next
   step: create a ticket in the support tool automatically, so the two parts connect.
4. **Production basics for the support tool:** login and roles, CSRF on the API, rate limits on the AI
   endpoints, real WhatsApp/email sending, pagination, and a paid API tier for stable latency.
5. **Watch costs live.** Log route, tokens and cost per answer to a table and chart them, to catch
   a routing change that quietly sends everything to the large model.

## Docs

- [Architecture](docs/ARCHITECTURE.md) · [RAG design](docs/RAG_DESIGN.md) · [Evaluation](docs/EVALUATION_STRATEGY.md)
- [AI guardrails](docs/AI_GUARDRAILS.md) · [Security](docs/SECURITY.md) · [Data privacy](docs/DATA_PRIVACY.md) · [API](docs/API_DOCUMENTATION.md)
- [Manual test checklist](docs/MANUAL_TEST_CHECKLIST.md): 43 checks for hallucination, safety, security and the support tool
- [AI_NOTES.md](AI_NOTES.md): where the AI got things wrong and how I caught it
- [CLAUDE.md](CLAUDE.md): instructions given to the AI coding tool
