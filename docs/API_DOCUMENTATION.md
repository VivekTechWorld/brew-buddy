# API documentation — Support tool

> Live, auto-generated docs (OpenAPI / Swagger via drf-spectacular) are at `/api/docs/` once the
> server is running. This file is the human summary. Every endpoint is covered by `support_tool/tests/test_api.py`.

Base path: `/api/v1/` · Auth: none (local demo — see SECURITY.md) · Format: JSON

## Orders

### `GET /api/v1/orders/search?q=<value>`

Search by **phone**, **order ID** or **AWB**. The type is detected from the input. Returns the customer and
**all** their orders, newest first.

| `q` example | Detected as |
|---|---|
| `9876500011` | phone (10 digits) |
| `DB10231` | order ID |
| `DL883201` | AWB |

```json
{
  "match_type": "order_id",
  "customer": {"phone": "9876500011", "name": "Asha R"},
  "orders": [
    {"order_id": "DB10233", "status": "packed", "created_at": "2026-11-25T09:05:00",
     "shipped_at": null, "delivered_at": null, "courier": null, "awb": null,
     "items": "Instant Coffee x3", "total": 747, "flags": []}
  ]
}
```
`404` if nothing matches · `400` if the input matches no known format.

### `GET /api/v1/flags/stuck-shipments`

Orders with `status = shipped` and `shipped_at` more than 7 days before `AS_OF_DATE`.

## Tickets

### `GET /api/v1/tickets/open`

Open tickets, each with the customer's latest order, a suggested reply and flags.

```json
[{
  "ticket_id": "T501",
  "customer": {"phone": "9876500011", "name": "Asha R"},
  "channel": "whatsapp", "created_at": "2026-11-26T11:00:00", "message": "where is my order??",
  "latest_order": {"order_id": "DB10233", "status": "packed"},
  "template": "packed",
  "suggested_reply": "Hi Asha, thanks for reaching out! Your order DB10233 (Instant Coffee x3) is packed…",
  "flags": ["stuck shipment: DB10231"]
}]
```
`template` is one of `packed`, `shipped`, `shipped_delayed`, `delivered`, `returned`, `no_order`.

### `GET /api/v1/flags/repeat-customers`

Customers with more than 1 open ticket.

### `POST /api/v1/tickets/{ticket_id}/polish`

Rewrites the suggested reply with the small Gemini model. Only the placeholder template is sent (no PII).

Response: `{"polished_reply": "...", "used_ai": true, "note": "", "model": "...", "input_tokens": 133, "output_tokens": 52}`.
If the model drops or invents a placeholder, or the call fails, `used_ai` is `false` and the
original template is returned with a `note`.

### `POST /api/v1/tickets/{ticket_id}/reply`

Saves the final (edited) reply and marks the ticket as replied.

Body: `{"final_text": "...", "used_ai": true}` → `201 Created`

## Brew Buddy (Part B)

### `POST /api/v1/chat`

Asks the optimized Brew Buddy pipeline. Phone numbers, AWBs, pincodes and emails are removed first.

Body: `{"question": "How long does cold brew last after opening?"}` (max 500 characters)

```json
{"answer": "Once opened, Daily Brew cold brew should be finished within 7 days...",
 "route": "llm:small", "model": "gemini-3.5-flash-lite", "served_model": "gemini-3.5-flash-lite",
 "reason": "simple", "retrieved_ids": ["kb-009", "kb-001", "kb-002"],
 "input_tokens": 326, "output_tokens": 29, "latency_s": 2.23, "cost_inr": 0.01485, "redacted": false}
```
`route` is `rule:order-status` or `cache` (no AI call, ₹0), `llm:small`, `llm:large`, or `fallback:*`.
`400` if the question is empty · `503` if Brew Buddy is not set up (no API key / index).

## Web pages

| URL | Purpose |
|---|---|
| `/` | Search page |
| `/tickets/` | Open tickets with editable suggested replies |
| `/flags/` | Stuck shipments + repeat customers |
| `/chat/` | Brew Buddy chat (Part B pipeline, shows route + cost per answer) |
| `/admin/` | Django admin |
| `/api/docs/` | Swagger UI |
