# Testing

Tests are organized into four tiers by CI cost and release risk.

## Tier matrix

| Tier | When | Runtime target / hard timeout | Automation |
|------|------|-------------------------------|------------|
| **P0 — Main gate** | Push to `main` after a protected `dev` → `main` merge (or any `main` push if `dev` is missing / unprotected); lint / typecheck / build | Soft targets: backend ~5 min, frontend ~3–8 min; job timeouts in [`ci.yml`](../../.github/workflows/ci.yml) | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) — gate + lint/build + unit suite via nightly; aggregator **`ci-ok`**. The only PR check into `main` is [`dev-source-branch`](../../.github/workflows/dev-source-branch.yml). |
| **P1 — Unit suite** | Same main-gate push (called from `ci.yml`) | Backend/frontend unit ~10 min each; redis &lt; 15 min | [`.github/workflows/nightly.yml`](../../.github/workflows/nightly.yml) (`workflow_call` only) |
| **P2 — Pre-release** | Not auto-triggered (`workflow_call` only; nothing calls it today) | &lt; 45 min (stack-smoke timeout 30) | [`.github/workflows/pre-release.yml`](../../.github/workflows/pre-release.yml) |
| **P3 — Staging manual** | Post-deploy validation | Human-driven | Checklist below |

Related security automation (not a test tier): [`.github/workflows/security.yml`](../../.github/workflows/security.yml) runs **gitleaks** (and path-filtered **pip-audit** / **npm audit**) only on the same main-gate push. Other branches have no Actions test/build/scan automation.

### P0 — Main gate (lint / build)

<!--
ci-ok keep: cursor/ci-ok-path-coverage (78bec9ed) historically guarded unclassified PR paths; path filters are unused while CI runs only on gated main pushes.
cursor/ai-brand-showcase stays unported because tip 617eef64 is only the agy-ai-tool spec already in docs/specs/agy-ai-tool.md.
cursor/eval-groq-prompts stays unported because the offline eval already lives in server/scripts/eval_groq_prompts.py.
cursor/space-theme stays unported because tip 35d7dbca has no space-theme commit and the atmosphere work was reverted.
cursor/unify-admin-list-rows stays unported because tip 9bf2af40 is not the unify commit and admin rows are already AdminDataRow.
pr-687-tmp stays unported because tip a2c261c4 pins weather while client/e2e/smoke.spec.ts expects weather in the tools catalog.
-->

Automation runs on **push to `main`** only when [`.github/scripts/main_gate.sh`](../../.github/scripts/main_gate.sh) allows it: a merged PR with base `main` and head `dev` while `dev` is protected, or any `main` push if `dev` is missing / unprotected. Feature branches and other PRs do not run tests, builds, or scans. Pull requests into `main` still run [`dev-source-branch`](../../.github/workflows/dev-source-branch.yml) so only `dev` can merge.

When the gate allows a run, [`ci.yml`](../../.github/workflows/ci.yml) executes:

- **drift** — communities drift guard
- **backend** — Ruff check/format and advisory mypy
- **frontend** — `npm run lint` / `format:check` and `build:check`
- **docker-build** — production images
- **unit-suite** — unit + redis via [`nightly.yml`](../../.github/workflows/nightly.yml)
- **ci-ok** — succeeds only when every job above succeeded; skipped gate runs leave `ci-ok` skipped so [`publish.yml`](../../.github/workflows/publish.yml) does not treat them as a green build

**Unit tests (pytest, Vitest) run in P1** (called from this workflow), not in the lint/build jobs.

[`ci-extended.yml`](../../.github/workflows/ci-extended.yml) is `workflow_call` only (nothing calls it today):

- **postgres-tests** — `pytest -m postgres` (Alembic + Postgres service; also marked `integration`)
- **e2e** — Playwright (`client/e2e/*.spec.ts`, smoke + admin-tools + built-shell) against compose API + preview
- **docs** — `scripts/generate_docs.py` freshness check + VitePress build

### P1 — Unit suite + redis (via nightly)

Invoked from `ci.yml` after the main gate ([`nightly.yml`](../../.github/workflows/nightly.yml), `workflow_call` only — no schedule, no manual Run):

- `pytest -m "not integration"` with coverage (mongomock + FakeRedis) — uploads `backend-coverage` artifact (XML + HTML, 14-day retention)
- `npm run test:coverage` — uploads `frontend-coverage` artifact (14-day retention)
- `pytest -m redis` — real Redis connectivity / round-trip (also marked `integration`)

Job logs stay in the Actions run UI (default retention). Postgres integration (`pytest -m postgres`), API Playwright, and docs freshness stay in [`ci-extended.yml`](../../.github/workflows/ci-extended.yml).

### P2 — Pre-release

[`pre-release.yml`](../../.github/workflows/pre-release.yml) is `workflow_call` only (nothing calls it today):

- Celery unit tests (`tests/test_celery_schedule.py`, `tests/test_celery_conf.py`)
- Compose stack smoke: migrate + API `:8000/api/health` + `/api/ready` (asserts `"mongodb":"ok"`)
- Nginx (dev-lite overlay) `:80/api/health` through the reverse proxy

Not yet in pre-release CI (manual / follow-up):

- Docker Compose `worker` profile smoke (one Celery task round-trip)
- `make reindex-search` smoke

### P3 — Staging manual (deferred from CI) {#p3-staging-manual-deferred-from-ci}

These are intentionally **not** automated in CI — flaky, vendor-dependent, or require live credentials:

- **Beat schedule firing** — verify cron tasks run on schedule in staging (not in CI)
- **RabbitMQ dead-letter queue** — inspect `celery.dlq` after a deliberate poison task; see [Deployment](/operations/deployment#celery-dead-letter-queue)
- **Telegram bot E2E** — `app/todobot/` has no CI container; validate via staging bot
- **Live Sentry** — trigger one deliberate 500 in staging; confirm issue in Sentry UI
- **Stripe live mode** — use test mode in CI; live keys only in staging manual

## Pytest markers

Defined in [`server/pyproject.toml`](../../server/pyproject.toml):

| Marker | Purpose |
|--------|---------|
| `postgres` | Requires `POSTGRES_TEST_URL` and Alembic migrations |
| `redis` | Requires reachable `REDIS_URL` (real instance, not FakeRedis) |
| `integration` | Slow multi-service / real-infra tests (excluded from the daily unit job) |
| `e2e_api` | Full HTTP pipeline including middleware |

Postgres and Redis integration modules carry both their specific marker and `integration`, so `-m "not integration"` keeps them out of the daily unit job.

## Coverage

- **Backend:** `pytest-cov` with `[tool.coverage.*]` in `server/pyproject.toml` (`fail_under = 65` on `app`, omitting todobot/migrations/seed). Daily P1 passes `--cov=app` and uploads XML/HTML reports.
- **Frontend:** Vitest `@vitest/coverage-v8` gates statements on well-tested paths (`components/ui`, `composables`, `utils`, `stores`, `platform`) with `statements: 25` in `client/vitest.config.ts`. Daily P1 runs `npm run test:coverage` and uploads the `coverage/` directory.

Line coverage is a regression floor, not a substitute for the feature coverage map below.

## Running tests locally

```bash
# Backend (CI-style, fast)
cd server && uv run pytest -m "not integration" -v --cov=app --cov-report=term-missing:skip-covered

# Postgres integration
POSTGRES_TEST_URL=postgresql+asyncpg://glorng:pass@127.0.0.1:5433/glorng \
  ENABLE_POSTGRES=true DATABASE_URL=$POSTGRES_TEST_URL \
  uv run pytest -m postgres -v

# Redis integration (with local Redis)
REDIS_URL=redis://:local@127.0.0.1:6379/0 uv run pytest -m redis -v

# Frontend
cd client && npm run test:coverage

# E2E (API must be up)
cd client && VITE_PUBLIC_ORIGIN=https://ci.example.test npm run build:check && \
  VITE_API_PROXY_TARGET=http://127.0.0.1:8000 npm run preview &
npm run e2e
```

## Coverage map (maintain vs build)

| Area | Status | Primary tests |
|------|--------|---------------|
| Auth (login, refresh, verify) | Maintain | `test_auth.py`, `test_refresh.py` |
| Reset password happy path | Built | `test_auth.py` |
| Admin tool APIs | Maintain | `server/tests/test_tools/`, per-tool modules |
| Tool permission matrix | Built | `test_tool_permissions.py` |
| CSRF middleware HTTP | Built | `test_csrf_middleware.py` |
| Middleware → app log | Built | `test_middleware_logging.py` |
| App logs API | Built + maintain | `test_app_logs_api.py` (level, message, request_id, date, pagination) |
| Audit trail | Built + maintain | `test_platform.py`, `test_audit_extended.py`, `test_audit_mutations.py` |
| Postgres audit/search | Built (manual `ci-extended` `postgres-tests`) | `test_postgres_integration.py` |
| Health / readiness | Built | `test_health.py`, `test_broker_health.py` |
| Sentry init (mock) | Built | `test_sentry_init.py` |
| Feature flags | Built | `test_feature_flags.py` |
| Celery beat registry | Built (P2 unit) | `test_celery_schedule.py`, `test_celery_conf.py` |
| Registry parity | Maintain | `test_platform_parity.py`, `services.parity.test.ts` |
| Portfolio / resume UI | Built | `resumeGlance.test.ts`, E2E smoke |
| Admin UI harness | Built | `adminToolHarness.test.ts` |
| Admin Playwright flows | Built (manual `ci-extended` e2e, including built-shell smoke) | `admin-tools.spec.ts` |

## Related

- [Contributing](/guide/contributing)
- [Database — tests](/operations/database#tests)
