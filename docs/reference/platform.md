# Platform overview

Gleb.Y is a **personal platform** where the same domain services power the public portfolio, admin panel, Telegram todobot, and background workers (embedded asyncio scheduler + in-process job queue).

Channels, data stores, and the module-as-service pattern: [Architecture](/guide/architecture).

## Service catalog

Registry source of truth: [`server/app/platform/registry.py`](../../server/app/platform/registry.py)

Exposed via `GET /api/platform/services` for the admin dashboard.

Full endpoint reference (public vs admin, capabilities, UI routes): [API & tools](/reference/api-tools).

## Platform pillars

Categories match [`registry.py`](../../server/app/platform/registry.py). Live slug table: [Architecture inventory (generated)](/generated/architecture-inventory).

| Pillar | Registry services (examples) |
|--------|------------------------------|
| **Productivity** | Email, Expenses |
| **Content** | Recipes, News, File share, URL shortener |
| **Utilities** | Calculator, Password / QR generators, Template cards, Weather, AI chat, Data extract, Health checker |
| **Operations** | Feedback, Audit, App logs, Search, API docs, DB maintenance |

**Tasks** are not a platform-tool slug. Capture and reminders run through the Telegram todobot (and Calendar sync); there is no tasks admin HTTP API. See [Telegram + tasks + calendar sync](/guide/telegram-tasks-calendar).

## Observability

Two complementary streams:

1. **Operational telemetry** — structured JSON logs (Loguru) + Sentry for debugging and incidents. Not queryable as audit.
2. **Audit trail** — `audit_events` table with `security` and `domain` categories. Reviewable at `/admin/audit-logs`.

Services emit audit events on mutations and auth flows. HTTP middleware correlates `request_id` and `user_id` in logs.

## Terminology

- **Platform tool** — a catalogued feature (slug in `registry.py`, e.g. `expenses`, `email`).
- **Expense `tool_name`** — vendor or product label on a spending row (e.g. Cursor, groceries); unrelated to platform-tool slugs.

## Related docs

- [Architecture](/guide/architecture) — channels, stores, request pipeline, module-as-service
- [Telegram + tasks + calendar sync](/guide/telegram-tasks-calendar) — todobot, outbox, Google Calendar
- [API & tools](/reference/api-tools) — public and admin endpoints, capabilities, programmatic access
- [Security](/reference/security) — CSP, auth, CSRF, sanitization, admin-tool risks
- [Database](/operations/database) — migrations and test database notes
