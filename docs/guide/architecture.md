# Architecture

Gleb.Y is a **public developer portfolio / CV website with curated interactive demo tools**.

::: info Ecosystem boundary & transitional modules (ADR 0003)
Per [ADR 0003](/adr/0003-ecosystem-boundaries-cv-and-demo-tools), **`portfolio-glorng`** is narrowing strictly to the public CV and interactive demo tools. The legacy **admin panel** (`/admin/*`: audit logs, app logs, DB maintenance, feedback/news admin), **backup runner**, and **Telegram `todobot` / personal tasks & expenses** described below are **transitional/deprecated** and scheduled for migration to **`swarm-board`** (backed by `config/catalog/`) or a standalone bot service. Do not add new admin/ops or personal-bot features to this repo.
:::

## Traffic flow

```
Browser → Nginx (:80)
  ├── /              → Vue client (:3000)
  ├── /admin/*       → Vue client (admin SPA)
  ├── /api/*         → FastAPI (:8000) → MongoDB / Redis
  ├── /s/:code       → FastAPI → redirect
  └── /f/:code       → FastAPI → file download (when UNTRUSTED_URL_TOOLS_ENABLED)

FastAPI + Todobot (with embedded scheduler) share MongoDB and a single Redis instance.
```

## Supported production topology

**Always:** Nginx, API, MongoDB, Redis (single instance).

| Mode | Scheduler / bot |
|------|-----------------|
| **Lite local** (`make` / `make dev`) | `todobot` (and embedded scheduler) stays off until `make dev-bot` |
| **Full prod** (`make prod`) | `todobot` starts (with embedded scheduler; scheduler-only if `TELEGRAM_BOT_TO_DO_TOKEN` is blank) |
| **Resume-first cut** (`make prod-resume`) | No `todobot` — 4 long-running containers (`mongodb`, `redis`, `server`, `nginx`) — see [Deployment §8](/operations/deployment#8-resume-first-cut) |

Public internet deploys should keep `UNTRUSTED_URL_TOOLS_ENABLED=false` so file-share and outbound health-checker routers are not mounted in the API process.

## Channels

| Channel | Entry | Uses |
|---------|-------|------|
| Public web | `/` | Resume/CV and curated public demo tools (on the [resume-first cut](/operations/deployment#8-resume-first-cut), nginx only proxies resume/GitHub/ecosystem status/health/`robots.txt`; demo-tool visibility moves to `config/catalog/portfolio-tools.yaml` via `swarm-board` `/api/public/portfolio-tools`) |
| Demo tools | `/tools`, `/calculator`, `/qr-generator`, `/recipes`, `/news`, … | Curated interactive demo tools |
| Admin panel *(transitional → `swarm-board`)* | `/admin` | Legacy ops hub via `/api/tools/*` and `/api/admin/*` (deprecated per ADR 0003) |
| Telegram bot & scheduler *(transitional → standalone / retire)* | `app.todobot.main` | Legacy tasks, reminders, expense logging, Calendar OAuth, and embedded scheduler (deprecated per ADR 0003) |
| In-process job queue *(transitional)* | `app.workers.queue` | Fire-and-forget verification/reset emails and calendar sync kicks inside `server` |

## Data stores

| Store | Role |
|-------|------|
| **MongoDB** | Sole primary database — users, tasks, reminders, recipes, expenses, files, audit events, search documents, app logs |
| **Redis** | Single instance for token blacklist, rate limits, response cache, Telegram FSM, email dispatch claims |

See [Database](/operations/database) for bootstrap and index initialization.

## Module-as-service pattern

```
Router (HTTP/auth) → Service (logic + audit) → MongoDB / Redis
Channel adapter (Vue page, bot handler) → Service
```

- Registry: [`server/app/platform/registry.py`](../../server/app/platform/registry.py)
- Business logic: `server/app/services/`
- HTTP routers: `server/app/routers/tools/`

## Generated inventory

The live platform catalog and Compose service list are exported by `make docs-generate`:

- [Architecture inventory (generated)](/generated/architecture-inventory) — `PLATFORM_SERVICES` + `docker-compose.yml` services
- [API endpoints (generated)](/generated/api-endpoints) — OpenAPI path table
- [ADRs](/adr/) — architecture decision records

## Request hardening pipeline

Every HTTP request passes through `RequestIdMiddleware` before route handlers. Rate limits attach per-route via FastAPI `Depends`.

```mermaid
sequenceDiagram
  participant Client
  participant Nginx
  participant Middleware as RequestIdMiddleware
  participant CSRF as csrf_origin_rejected
  participant Route
  participant Redis as RateLimiter

  Client->>Nginx: HTTP
  Nginx->>Middleware: proxy
  Middleware->>Middleware: request_id, optional body log redaction
  Middleware->>CSRF: cookie mutating /api (non-dev)
  alt rejected
    CSRF-->>Client: 403 Origin not allowed
  end
  Middleware->>Route: call_next
  Route->>Redis: Depends rate limit
  Route-->>Client: response + X-Request-ID
```

### Request ID middleware

[`server/app/core/middleware.py`](../../server/app/core/middleware.py):

1. Assigns `X-Request-ID` (from header or new UUID)
2. Optionally resolves `user_id` from access token for log correlation
3. Optionally logs sanitized request bodies when `LOG_REQUEST_BODIES=true`
4. Runs CSRF origin check (staging/production cookie auth)
5. Logs request duration; adds `X-Request-ID` to the response

Context vars (`request_id`, `user_id`) feed structured logs and audit correlation.

### CSRF (staging/production, cookie auth)

[`server/app/core/csrf.py`](../../server/app/core/csrf.py) — origin/referer allowlist, not double-submit tokens:

- Applies to mutating `/api` requests with an `access_token` cookie
- `/api/auth/refresh` with a `refresh_token` **cookie** also requires origin
- Body-only refresh (`{"refresh_token": "..."}`) is exempt
- Bearer-only clients skip CSRF

Details: [Security — CSRF](/reference/security#csrf-and-cors).

### Rate limiting

[`server/app/core/rate_limit.py`](../../server/app/core/rate_limit.py) — Redis fixed-window via atomic Lua (`INCR` + `EXPIRE` on first hit). Keys: `rl:{path}:{ip}`; IP from nginx `X-Real-IP`.

Abuse-sensitive routes **fail closed** (503) when Redis is down; general API traffic fails open.

### Bounded request bodies

Webhook and Stripe endpoints use [`read_request_body_bounded`](../../server/app/core/uploads.py) (1 MB cap) to reject oversized payloads before signature verification.

## Observability

Two complementary streams:

1. **Operational telemetry** — structured JSON logs (Loguru) + Sentry errors. Not queryable as audit.
2. **Audit trail** — `audit_events` with `security` and `domain` categories. Review at `/admin/audit-logs`.

How to retain and browse both streams: [Logging](/operations/logging).

Health: `/api/health` (liveness), `/api/ready` (Mongo + Redis).

## Related

- [Telegram + tasks + calendar sync](/guide/telegram-tasks-calendar)
- [Platform overview](/reference/platform)
- [Security](/reference/security)
- [Logging](/operations/logging)
- [API & tools](/reference/api-tools)
- [Architecture inventory (generated)](/generated/architecture-inventory)

Local Gortex Mermaid dumps under `docs/architecture/` (gitignored) are agent/export artifacts, not part of this handbook — see that folder’s README.
