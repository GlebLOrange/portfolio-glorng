# Deployment

Production runbook for starting and operating the Docker Compose stack ([`docker-compose.prod.yml`](../../docker-compose.prod.yml)).

## Navigation

1. [Prerequisites](#1-prerequisites) — Docker, ports, repo checkout
2. [Env file](#2-env-file) — `.env` from [`.env.example`](../../.env.example)
3. [Start stack](#3-start-stack) — `make prod` / `make prod-cloudflare` / resume targets
4. [First-boot extras](#4-first-boot-extras) — seed admin, reindex search
5. [Verify](#5-verify) — `ps`, health, ready
6. [Day-2 ops](#6-day-2-ops) — logs, stop, rebuild (prod compose file)
7. [Optional add-ons](#7-optional-add-ons) — Postgres, AI search, Cloudflare
8. [Resume-first cut](#8-resume-first-cut) — public CV only; later tools on GitHub Project

Later: [GitHub publish (mirror + images)](#github-publish-mirror--ghcr) · [Sentry releases](#sentry-releases-optional-ci) · [Staging checks](#staging-manual-checks-p3) · [Celery DLQ](#celery-dead-letter-queue)

GitHub / CI gates (development vs production): [DevOps checklist](/operations/devops-checklist#development-vs-production-github--cicd).

---

## 1. Prerequisites

**Why:** Prod expects Docker Compose on the host and free publish ports before anything starts.

- Docker Engine + Compose v2 on the deploy host
- Repo checkout at the revision you want to run
- Port **80** free (nginx). Port **443** free only if you use Cloudflare origin TLS
- Prod compose enables log rotation (`10m` × 3), `no-new-privileges`, and `init` on services

Compose service inventory: [architecture inventory (generated)](/generated/architecture-inventory).

## 2. Env file

**Why:** Containers mount `./.env` read-only; startup validates production secrets before the API stays up.

1. Copy [`.env.example`](../../.env.example) to `.env` and fill blanks (there is no `.env.production.example` in the repo).
2. Set `APP_ENV=production`.
3. Strong secrets (validated at startup in [`settings.py`](../../server/app/settings.py)):
   - `JWT_SECRET` — 32+ chars, no weak markers (JWT signing only)
   - `FERNET_SECRET` — 32+ chars, must differ from `JWT_SECRET`
   - `REDIS_PASSWORD`, `MONGODB_PASSWORD` (and `POSTGRES_PASSWORD` if Postgres is enabled)
   - `RABBITMQ_PASSWORD` — 16+ chars (API `depends_on` RabbitMQ even on the resume cut)
   - `REDIS_CACHE_URL` pointing at the `redis-cache` service (cache isolation; staging/production warn if shared with `REDIS_URL`)
   - Optional EDOT: `OTEL_EXPORTER_OTLP_ENDPOINT` + `OTEL_EXPORTER_OTLP_HEADERS` (see [Configuration](/reference/configuration#edot-opentelemetry-opt-in))
4. `CORS_ORIGINS` — explicit HTTPS origins (no `*`).
5. `BASE_URL` — public HTTPS origin (sitemap, robots, redirects). Set `VITE_PUBLIC_ORIGIN` to the same value so the SPA build bakes correct Open Graph image URLs (compose falls back to `BASE_URL` when unset).
6. `RUN_MIGRATIONS=false` and `RUN_SEED=false` — schema work goes through the one-shot `migrate` service, not API boot seed.
7. `UNTRUSTED_URL_TOOLS_ENABLED=false` — keep yt-dlp, file-share, and the outbound health checker unmounted.
8. `LOG_REQUEST_BODIES=false`. Do not set a Telegram bot token on the resume cut (an empty token makes `todobot` exit; resume Make targets do not start that container).

Headers, CSRF, Redis fail-open/closed, and cookie rules: [Security](/reference/security). Databases stay off the host network; only nginx publishes `80` (and `443` with Cloudflare).

**Public SPA loading:** `/` paints from client `RESUME_FALLBACK` even if the API is down. On the full stack, `/news` shows a list skeleton until the API responds. CSS remains a single Tailwind bundle (~126 KB raw) — route-level CSS split is deferred unless LCP regresses after deploy.

Process env overrides dotenv when you inject secrets without editing `.env`. Full variable list: [Configuration](/reference/configuration).

## 3. Start stack

**Why:** One Make target builds images, runs migrations, builds the SPA into a volume, then brings nginx + API + workers up detached.

```bash
make prod                     # full stack: docker-compose.prod.yml + cache overlay
make prod-cloudflare          # same + :443 origin TLS for Cloudflare Full (strict)
make prod-resume              # CV-only: skips worker, beat, todobot; nginx API allowlist
make prod-resume-cloudflare   # resume cut + Cloudflare overlay
```

Equivalent of `make prod`:

```bash
DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 \
  docker compose -f docker-compose.prod.yml -f docker-compose.cache.yml up --build -d
```

Equivalent of `make prod-cloudflare` (cache overlay included):

```bash
DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 \
  docker compose -f docker-compose.prod.yml -f docker-compose.cloudflare.yml -f docker-compose.cache.yml up --build -d
```

**Full `make prod` always starts** (no Compose profiles on these services):

| Service | Role |
|---------|------|
| `mongodb`, `redis`, `redis-cache`, `rabbitmq` | Data / cache / broker |
| `migrate` | One-shot DB init; exits 0 before app containers start |
| `server` | FastAPI (uvicorn, 4 workers) |
| `worker`, `beat` | Celery worker + beat |
| `todobot` | Telegram bot |
| `client` | One-shot SPA build into `client_dist` volume |
| `nginx` | Publishes `:80`, serves SPA, proxies `/api` |

Boot order (depends_on): Mongo healthy → `migrate` completes → `server` / `worker` / `beat` / `todobot` start; `client` completes → `nginx` starts once `server` is healthy.

Cloudflare edge (DNS, origin certs, Real-IP): [Cloudflare](/operations/cloudflare). Later tools to turn on after the resume cut: GitHub issues labeled [`roadmap`](https://github.com/GlebLOrange/portfolio-glorng/labels/roadmap) on the [Production roadmap](https://github.com/users/GlebLOrange/projects/5) Project (Later / Next / Now / Done — you set order by moving cards). Milestone for this cut: [Resume on the public internet](https://github.com/GlebLOrange/portfolio-glorng/milestone/1).

## 4. First-boot extras

**Why:** Migrations run automatically; admin user and search backfill do not.

```bash
# Bootstrap admin once (requires SEED_PASSWORD in .env)
make seed-db

# Backfill search index after first deploy or schema changes
make reindex-search
```

Resume chunks upsert on API startup when `AI_SEARCH_ENABLED=true`. Other sources index on create/update; `reindex-search` backfills existing rows.

## 5. Verify

**Why:** Confirm containers are up and the edge can reach the API.

```bash
docker compose -f docker-compose.prod.yml ps

curl -sf http://127.0.0.1/api/health
curl -sf http://127.0.0.1/api/ready
# or, with a public domain / Cloudflare:
curl -sf https://your-domain/api/health
curl -sf https://your-domain/api/ready
```

| Endpoint | Purpose |
|----------|---------|
| `GET /api/health` | Liveness |
| `GET /api/ready` | MongoDB, Redis, broker readiness; Redis memory warnings |

Success: long-running services `running` / healthy; `migrate` and `client` exited 0; both curls return HTTP 200.

## 6. Day-2 ops

**Why:** Bare `make logs` / `make down` use default compose files and **omit** `docker-compose.prod.yml`. Prefer explicit `-f` for prod.

```bash
# Logs (follow)
docker compose -f docker-compose.prod.yml logs -f
docker compose -f docker-compose.prod.yml logs -f server nginx

# Stop (keeps volumes)
docker compose -f docker-compose.prod.yml down

# Rebuild and restart after image/code changes
make prod
# or Cloudflare overlay:
make prod-cloudflare
```

Exec into a service (example for Celery / seed helpers that use `docker compose exec`):

```bash
docker compose -f docker-compose.prod.yml exec server sh
```

Backups and restore: [Backup & restore](/operations/backup-restore). Migrations detail: [Database](/operations/database).

## 7. Optional add-ons

| Add-on | How | Needs |
|--------|-----|-------|
| Postgres secondary | `docker compose -f docker-compose.prod.yml -f docker-compose.cache.yml --profile postgres up --build -d` | `ENABLE_POSTGRES=true`, `DATABASE_URL`, `POSTGRES_*` |
| AI search | Env flags below + `make reindex-search` | `GROQ_API_KEY` |
| Cloudflare origin TLS | `make prod-cloudflare` | Origin cert under `deploy/cloudflare/` — see [Cloudflare](/operations/cloudflare) |

**Not profiled in prod:** `worker`, `beat`, and `todobot` always start with `make prod`. Configure `TELEGRAM_BOT_TO_DO_TOKEN` (and allowed user ID) so the bot does not crash-loop; set Celery broker URL / RabbitMQ password as in the env template. The resume Make targets omit those three containers — see [Resume-first cut](#8-resume-first-cut).

### AI search in production

Set in `.env`:

- `AI_SEARCH_ENABLED=true`
- `GROQ_API_KEY=...`
- `VITE_AI_SEARCH_ENABLED=true` (UI only; rebuild client via `make prod`)

Run `make reindex-search` after deploy or schema changes.

### Firebase Analytics in production

Google Analytics is Firebase Analytics in this repo (no separate gtag.js / GTM stack). Client code already loads it after the cookie banner’s Analytics category is accepted.

1. In host `.env` (never commit these values), set:
   - `VITE_FIREBASE_ENABLED=true`
   - `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_APP_ID`, `VITE_FIREBASE_MEASUREMENT_ID`
2. Rebuild the client so Vite bakes the IDs into the SPA: `make prod`, `make prod-resume`, or `make prod-resume-cloudflare` (same `VITE_FIREBASE_*` build args on the `client` service).
3. Visitors must accept the Analytics cookie category; reject keeps collection off.
4. Prod CSP already allows Google Tag Manager / Analytics / Firebase hosts ([`security_headers.prod.conf`](../../nginx/security_headers.prod.conf)).

Blank template: [`.env.example`](../../.env.example). Roadmap card: [#982](https://github.com/GlebLOrange/portfolio-glorng/issues/982) (move to Done only after a live deploy with real IDs is verified).

## 8. Resume-first cut

**Why:** Publish `/` (portfolio page + PDF CV) behind Cloudflare without opening news, tools, auth, or media shares. Hetzner SKU and DNS stay deferred until you pick a box and a domain. There is no Markdown resume download (`GET /api/resume` + `GET /api/resume/pdf` only).

```bash
make prod-resume
make prod-resume-cloudflare
```

| Piece | Behavior |
|-------|----------|
| SPA | `VITE_PUBLIC_SURFACE=resume` — nav is portfolio only; router allows `/` and `/privacy`; other paths render the not-found page (Home + privacy only) |
| nginx | [`locations.resume.conf`](../../nginx/locations.resume.conf) proxies `GET`/`HEAD` `/api/resume`, `/api/resume/pdf`, `/api/github/repos`, `/api/health`, and `/robots.txt`. `/sitemap.xml`, `/og/`, `/amp`, other `/api/*`, `/s/`, `/f/`, `/media/` → custom [`404.html`](../../client/public/404.html) with status 404 |
| Headers | Still mounts [`security_headers.prod.conf`](../../nginx/security_headers.prod.conf) + HSTS (same as full prod) |
| Services | `mongodb`, `redis`, `redis-cache`, `rabbitmq`, `migrate`, `server`, `client`, `nginx` — no `worker`, `beat`, or `todobot` |
| Database | MongoDB stays primary (`PRIMARY_DATABASE=mongodb`). Postgres stays optional and off on this cut |
| Broker | RabbitMQ starts idle because the API `depends_on` it |
| Host ports | Only nginx publishes `80` (and `443` with Cloudflare). Do not publish `:8000` |

**Errors and logs on this cut:** Closed paths 404 at nginx, so they never reach the API and do not create app-log lines. `/api/health` stays in `PROBE_LOG_SKIP_PATHS`. `LOG_REQUEST_BODIES` stays false in production. Proxied resume routes keep JSON `{"detail": ...}` from the API handlers in [`main.py`](../../server/app/main.py); unhandled exceptions still log to stderr/Sentry with a generic 500 body. The static edge 404 does not echo the request URI. Day-to-day retention: [Logging](/operations/logging).

Floor for the VPS is about **4 GB RAM** (Mongo + Redis ×2 + RabbitMQ + API still run). Provider is Hetzner; SKU is not chosen in-repo. When you buy: Ubuntu + Docker Compose, SSH from your IP only, 80/443 from Cloudflare ranges only. Details: [Cloudflare](/operations/cloudflare), [Security](/reference/security).

Tool rollout order is not listed here. Use the [Production roadmap](https://github.com/users/GlebLOrange/projects/5) board (Later → Next → Now → Done).

Config test only (no VPS required):

```bash
make prod-resume-nginx-test
```

---

## GitHub publish (mirror + GHCR)

After each successful **CI** run on **`main`**, [`.github/workflows/publish.yml`](../../.github/workflows/publish.yml) runs automatically:

| Job | What it does |
|-----|----------------|
| `mirror-bitbucket` | Pushes the same commit as GitHub `main` to Bitbucket (`refs/heads/main`). Skipped with a log line if secrets are missing. |
| `publish-server-image` | Builds [`server/Dockerfile`](../../server/Dockerfile) target `production` and pushes to GHCR. |

**Git:** Pull requests and reviews stay on GitHub only; Bitbucket is a backup mirror of `main`, not a second PR target.

**Images:** One image covers `server`, `migrate`, `worker`, `beat`, and `todobot` in prod (same Dockerfile). Tags:

- `ghcr.io/gleblorange/portfolio-glorng-server:<git-sha>`
- `ghcr.io/gleblorange/portfolio-glorng-server:main`

The client SPA is not published to GHCR (Firebase build args come from host `.env` at `make prod`). **Production deploy on the host still uses `make prod` / local `docker compose build`** unless you later point Compose at these tags.

**One-time GitHub Actions secrets** (repo **Settings → Secrets and variables → Actions**):

| Secret | Value |
|--------|--------|
| `BITBUCKET_REPO` | Bitbucket slug `workspace/repository` (no `.git`) |
| `BITBUCKET_TOKEN` | Bitbucket repository access token with **repository write** |

Create an empty Bitbucket Cloud repo first. The workflow file must be on `main` before the first automatic run.

---

## Sentry releases (optional CI)

Client sourcemap upload is gated on GitHub Actions secrets (workflow [`sentry-release.yml`](../../.github/workflows/sentry-release.yml)):

| Secret / env | Purpose |
|--------------|---------|
| `SENTRY_AUTH_TOKEN` | Auth for `@sentry/vite-plugin` (required to run the job) |
| `SENTRY_ORG` / `SENTRY_PROJECT` | Sentry org and project slugs |
| `VITE_CLIENT_SENTRY_DSN` | Runtime DSN (build-time Vite env on the deploy host, not the upload token) |
| `SERVER_SENTRY_DSN` | Server/worker DSN on the API host |
| `SERVER_SENTRY_RELEASE` / `VITE_CLIENT_SENTRY_RELEASE` | Same release string on client build and server so events group |

The workflow is **disabled during development** (`if: false`, no `v*` tag trigger). Before production, restore the tag trigger and job `if` in [`sentry-release.yml`](../../.github/workflows/sentry-release.yml), then run **Actions → sentry-release → Run workflow** or push a `v*` tag. Without `SENTRY_AUTH_TOKEN`, the job stays skipped. Staging still needs a manual deliberate-500 check after deploy.

## Staging manual checks (P3)

Not automated in CI — run after deploy when credentials are available:

- Beat schedule firing on cron
- Telegram bot E2E (`app/todobot/`)
- Live Sentry — deliberate 500 in staging
- Stripe live mode (test mode in CI)
- Celery DLQ inspect/replay (below)

Full tier matrix: [Testing — P3](/reference/testing#p3-staging-manual-deferred-from-ci).

## Celery dead-letter queue

Workers consume only the durable `celery` queue (`-Q celery`). Final task failures publish a JSON payload to `celery.dlq` (also used as the RabbitMQ DLX target for rejected messages). Workers never consume the DLQ.

**Upgrade note:** Changing queue arguments requires recreating the queue once if an old `celery` queue already exists without DLX args:

```bash
docker compose -f docker-compose.prod.yml exec rabbitmq rabbitmqctl delete_queue celery
# restart worker so Celery redeclares the queue with DLX args
```

**Inspect:**

```bash
docker compose -f docker-compose.prod.yml exec rabbitmq rabbitmqctl list_queues name messages consumers
```

Management UI (when exposed): queue `celery.dlq` → get messages; copy `task` / `args` / `kwargs` from the JSON body.

**Replay a DLQ payload** (manual):

```bash
docker compose -f docker-compose.prod.yml exec server python -c "
from app.workers.celery_app import celery_app
celery_app.send_task('TASK_NAME', args=[...], kwargs={...})
"
```

Replace `TASK_NAME` / args from the DLQ message. After a successful replay, ack/purge that DLQ message in the management UI.

## Related

- [Database](/operations/database) — migrations and seeds
- [Logging](/operations/logging) — audit trail vs app logs
- [Backup & restore](/operations/backup-restore)
- [Cloudflare](/operations/cloudflare)
- [Security](/reference/security)
- [DevOps checklist](/operations/devops-checklist)
