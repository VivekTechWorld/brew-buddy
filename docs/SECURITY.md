# Security

Scope: a local take-home project with synthetic data. These are the controls in place and what would
change before a real deployment.

## Secrets

- All secrets (Gemini key, MySQL password, Django `SECRET_KEY`) live in `.env`, which is git-ignored.
- `.env.example` lists every variable with empty / dummy values.
- No secrets in code, config YAML, logs or AI session logs (check `ai-logs/` before committing).

## Django app

| Control | How |
|---|---|
| Authentication | **None, by decision** — local demo only. Django Admin (`/admin`) still uses its built-in superuser login |
| CSRF | Django admin forms are CSRF-protected. The JSON API (`/api/v1/...`) is **not**: DRF only enforces CSRF together with session login, and we have no login. Fine on localhost; production adds login + CSRF (see below) |
| SQL injection | Django ORM with parameterised queries only; no string-built SQL |
| XSS | Django template auto-escaping; customer messages are never rendered with `|safe` |
| Input validation | Search input validated by type (phone = 10 digits, order ID = `DB` + digits, AWB = letters+digits) |
| Debug | `DJANGO_DEBUG` from env; must be `false` outside local dev |
| Allowed hosts | `DJANGO_ALLOWED_HOSTS` from env |

## LLM-specific

- Prompt injection and PII handling: see `AI_GUARDRAILS.md` and `DATA_PRIVACY.md`.
- With no auth, the "Polish with AI" and Brew Buddy chat (`/api/v1/chat`) endpoints could be called by
  anyone who can reach the server, spending API credit. Acceptable because the server runs only on
  localhost for the demo. The chat caps questions at 500 characters.
- Chat answers are inserted with `textContent`, never `innerHTML`, so a model reply can't inject HTML.

## Before production (not done here)

- HTTPS + secure cookies (`SESSION_COOKIE_SECURE`, `CSRF_COOKIE_SECURE`, HSTS)
- Login for all support pages + API (`LoginRequiredMixin`, DRF `IsAuthenticated`), role-based
  permissions (agent vs admin), rate limiting on the polish and chat endpoints
- Least-privilege MySQL user (no root), backups, secrets manager instead of `.env`
- Dependency scanning (`pip-audit`) in CI
