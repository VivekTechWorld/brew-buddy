# Architecture

> Status: design agreed before implementation. Updated as the code is built.

## 1. Overview

One repo, two independent parts that share a small `common/` layer.

```
                     ┌──────────────────────────────────────────────┐
                     │ common/  settings · Gemini client · pricing  │
                     │          PII masking · logging               │
                     └───────────────┬──────────────────────────────┘
              ┌──────────────────────┴───────────────────────┐
              ▼                                              ▼
   PART B: brewbuddy/ (CLI, no DB)              PART C: support_tool/ (Django + MySQL)
```

- Part B does **not** need MySQL or Django. It runs as a plain Python pipeline.
- Part C uses `common/` only for the optional "Polish with AI" button.

## 2. Part B — Brew Buddy request flow

```
question
   │
   ▼
[1] Intent rules (intents.py) ── order-status? ──► fixed handover reply      (no LLM call)
   │
   ▼
[2] Answer cache (cache.py) ──── hit? ──────────► cached answer             (no LLM call)
   │
   ▼
[3] Hybrid retrieval (retrieval/)
      BM25 top-k  ┐
                  ├─ Reciprocal Rank Fusion ─► top 3 KB entries
      Vector top-k┘  (ChromaDB + Gemini embeddings)
      + kb-003 forced in for medical questions
   │
   ▼
[4] Router (router.py, rules from config/routing.yaml)
      medical / angry / weak retrieval / multi-part  ─► LARGE model
      everything else                                ─► SMALL model
   │
   ▼
[5] Result record: answer, route, model, tokens (from API), latency, cost
```

| Step | Saves | Why this design |
|---|---|---|
| Intent rules | Whole LLM call | Order questions always get the same answer (kb-004), so an LLM adds cost, not value |
| Cache | Whole LLM call | Repeated FAQs are common in support |
| Hybrid retrieval | ~80–90% input tokens | Send 3 entries, not the whole KB. BM25 catches exact terms, vectors catch meaning + Hinglish |
| Rule-based router | Price per token | Rules are free; an LLM classifier would add a call to every question |

`baseline.py` is kept as given (whole KB + large model) for a fair comparison.

## 3. Part C — Support tool

Django project with two apps, layered:

```
Browser (Django templates + vanilla JS)        Django Admin (/admin)
        │                                             │
        ▼                                             │
views.py / api/ (DRF)      ← HTTP only                │
        │                                             │
        ▼                                             │
services.py                ← business logic (search, reply templates, flags)
        │                                             │
        ▼                                             ▼
models.py (Django ORM)  ───────────────────────►  MySQL 8
```

| App | Models | Services |
|---|---|---|
| `orders` | Customer, Order | search (phone / order ID / AWB), stuck-shipment flag |
| `tickets` | Ticket, TicketReply | open tickets + latest order, reply templates, AI polish, repeat-customer flag |

### Data model

```
Customer (phone PK, name)
Order    (order_id PK, customer FK, created_at, status, courier, awb UNIQUE NULL,
          pincode, items, total, shipped_at NULL, delivered_at NULL)
          index (customer, created_at)      → search + newest-first from one index
          index (status, shipped_at)        → stuck-shipment flag
Ticket   (ticket_id PK, customer FK, created_at, channel, message, status)
          index (status, customer)          → open tickets + "more than 1 open" flag
TicketReply (id, ticket FK, suggested_text, final_text, used_ai, created_at)  → audit of what was sent
```

## 4. Key decisions

| Decision | Choice | Alternative considered | Reason |
|---|---|---|---|
| Retrieval | Hybrid BM25 + vector | BM25 only / vector only | Same cost as vector-only (BM25 is free); better on both exact terms and Hinglish |
| Vector store | ChromaDB (local, persistent) | NumPy file, FAISS | Real vector DB with metadata; behind an interface so it can be swapped |
| Router | Rules | LLM classifier | Free, explainable, no extra call per question |
| Web framework | Django | FastAPI | Built-in admin for support team, ORM + migrations, auth |
| Database | MySQL 8 | SQLite | Production-like client/server DB; real indexes for the 1-lakh question |
| UI | Templates + vanilla JS | React | Internal tool; no build step keeps setup under 5 minutes |
| "Today" | `AS_OF_DATE` env var | `now()` | Reproducible flags on fixed sample data |

## 5. Scaling path

| Growth | Change |
|---|---|
| KB 20 → 10k+ entries | Chroma already scales to this; beyond: pgvector / managed vector DB. BM25 → Elasticsearch/OpenSearch |
| Many questions/day | Cache query embeddings + answers in Redis; batch eval jobs |
| New LLM provider | Add one class implementing `LLMClient` in `common/llm/` |
| New country (Dubai) | `config/locales/<country>.yaml` + KB entries tagged by region (see README bonus) |
| 1 lakh+ orders | Existing B-tree indexes keep lookups O(log n); add read replica / pagination later |
