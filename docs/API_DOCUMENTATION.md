# API documentation — Support tool

> Status: planned endpoints. Live, auto-generated docs (OpenAPI / Swagger via drf-spectacular) are at
> `/api/docs/` once the server is running. This file is the human summary.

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
  "ticket_id": "T501", "channel": "whatsapp", "message": "where is my order??",
  "latest_order": {"order_id": "DB10233", "status": "packed"},
  "suggested_reply": "Hi Asha, your order DB10233 is packed and will ship within 1–2 business days…",
  "flags": ["repeat_customer"]
}]
```

### `GET /api/v1/flags/repeat-customers`

Customers with more than 1 open ticket.

### `POST /api/v1/tickets/{ticket_id}/polish`

Rewrites the suggested reply with the small Gemini model. Only the placeholder template is sent (no PII).

Response: `{"polished_reply": "...", "model": "...", "input_tokens": 0, "output_tokens": 0}`

### `POST /api/v1/tickets/{ticket_id}/reply`

Saves the final (edited) reply and marks the ticket as replied.

Body: `{"final_text": "...", "used_ai": true}` → `201 Created`

## Web pages

| URL | Purpose |
|---|---|
| `/` | Search page |
| `/tickets/` | Open tickets with editable suggested replies |
| `/flags/` | Stuck shipments + repeat customers |
| `/admin/` | Django admin |
| `/api/docs/` | Swagger UI |
