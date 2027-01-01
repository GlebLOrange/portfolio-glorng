# Deployment

Production runbook for starting and operating the Docker Compose stack ([`docker-compose.prod.yml`](../../docker-compose.prod.yml)).

## Navigation

1. [Prerequisites](#1-prerequisites) — Docker, ports, repo checkout
2. [Env file](#2-env-file) — `.env` from [`.env.example`](../../.env.example)
3. [Start stack](#3-start-stack) — `make prod-live` / `make prod-resume` / `make prod-resume-cloudflare` / `make prod`
4. [First-boot extras](#4-first-boot-extras) — seed admin, reindex search
5. [Verify](#5-verify) — `ps`, liveness, readiness
6. [Day-2 ops](#6-day-2-ops) — logs, stop, rebuild (prod compose file)
7. [Optional add-ons](#7-optional-add-ons) — AI search, Firebase Analytics, Cloudflare
8. [Resume-first cut](#8-resume-first-cut) — public CV only; later tools on GitHub Project

Later: [GitHub deploy to the VPS](#github-deploy-to-the-vps) · [GitHub publish (mirror + images)](#github-publish-mirror--ghcr) · [Sentry releases](#sentry-releases-optional-ci) · [Staging checks](#staging-manual-checks-p3)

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
   - `REDIS_PASSWORD`, `MONGODB_PASSWORD` — 16+ chars, no weak markers
4. `CORS_ORIGINS` — explicit HTTPS origins (no `*`).
5. `BASE_URL` — public HTTPS origin (sitemap, robots, redirects). Set `VITE_PUBLIC_ORIGIN` to the same value so the SPA build bakes correct Open Graph image URLs (compose falls back to `BASE_URL` when unset).
6. `RUN_MIGRATIONS=false` and `RUN_SEED=false` — schema work goes through the one-shot `migrate` service, not API boot seed.
7. `UNTRUSTED_URL_TOOLS_ENABLED=false` — keep file-share and the outbound health checker unmounted on the public internet.
8. `LOG_REQUEST_BODIES=false`. On the resume-first cut, `todobot` is not started; on full `make prod`, leaving `TELEGRAM_BOT_TO_DO_TOKEN` blank runs `todobot` in scheduler-only mode without Telegram polling.

Headers, CSRF, Redis fail-open/closed, and cookie rules: [Security](/reference/security). Databases stay off the host network; only nginx publishes `80` (and `443` with Cloudflare).

**Public SPA loading:** `/` paints from client `RESUME_FALLBACK` even if the API is down. On the full stack, `/news` shows a list skeleton until the API responds. CSS remains a single Tailwind bundle — route-level CSS split is deferred unless LCP regresses after deploy.

Process env overrides dotenv when you inject secrets without editing `.env`. Full variable list: [Configuration](/reference/configuration).

## 3. Start stack

**Why:** One Make target builds images, runs MongoDB schema setup, builds the SPA into a volume, then brings nginx + API (+ `todobot` on full prod) up detached.

```bash
make prod-live                # live VPS: resume-tunnel + docker-compose.ecosystem.yml (127.0.0.1:8080)
make prod-resume-tunnel       # CV-only loopback (127.0.0.1:8080) behind cloudflared (no open 80/443)
make prod-resume              # CV-only: mongodb, redis, migrate, server, client, nginx (no todobot)
make prod-resume-cloudflare   # resume cut + :443 Cloudflare origin TLS
make prod                     # full stack: docker-compose.prod.yml + cache overlay
make prod-cloudflare          # full stack + :443 origin TLS for Cloudflare Full (strict)
```

Equivalent of `make prod-live` (production checkout on the VPS):

```bash
NGINX_HTTP_BIND=127.0.0.1:8080 docker compose \
  -f docker-compose.prod.yml -f docker-compose.cache.yml \
  -f docker-compose.resume-tunnel.yml -f docker-compose.ecosystem.yml \
  up --build -d mongodb redis migrate server client nginx
```

`make prod-resume-tunnel` omits [`docker-compose.ecosystem.yml`](../../docker-compose.ecosystem.yml). Use `make prod-live` when the API must join the external `ecosystem-internal` network.

Equivalent of `make prod-resume`:

```bash
DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 \
  docker compose -f docker-compose.prod.yml -f docker-compose.cache.yml -f docker-compose.resume.yml \
  up --build -d mongodb redis migrate server client nginx
```

Equivalent of `make prod`:

```bash
DOCKER_BUILDKIT=1 COMPOSE_DOCKER_CLI_BUILD=1 \
  docker compose -f docker-compose.prod.yml -f docker-compose.cache.yml up --build -d
```

**Full `make prod` services:**

| Service | Role |
|---------|------|
| `mongodb`, `redis` | Primary document store and cache / rate-limit store |
| `migrate` | One-shot MongoDB schema init; exits 0 before app containers start |
| `server` | FastAPI (uvicorn, `${UVICORN_WORKERS:-2}` workers) + in-process job queue |
| `todobot` | Telegram bot + embedded Mongo-polled asyncio scheduler (omitted on `prod-resume`) |
| `client` | One-shot SPA build into `client_dist` volume |
| `nginx` | Publishes `:80` (and `:443` with Cloudflare), serves SPA, proxies `/api` |

Boot order (`depends_on`): Mongo healthy → `migrate` completes → `server` (and `todobot` on full prod) start; `client` completes → `nginx` starts once `server` is healthy.

Cloudflare edge (DNS, origin certs, Real-IP): [Cloudflare](/operations/cloudflare). Later tools to turn on after the resume cut: GitHub issues labeled [`roadmap`](https://github.com/GlebLOrange/portfolio-glorng/labels/roadmap) on the [Production roadmap](https://github.com/users/GlebLOrange/projects/5) Project.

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
# Live VPS / tunnel bind:
curl -sf http://127.0.0.1:8080/api/health
# Readiness is not published on the resume-first edge. Probe the API process:
docker compose -f docker-compose.prod.yml exec -T server \
  wget -qO- http://127.0.0.1:8000/api/ready
# or, with a public domain / Cloudflare:
curl -sf https://your-domain/api/health
curl -sf https://your-domain/api/resume
curl -sf https://your-domain/api/status/ecosystem
```

| Endpoint | Purpose |
|----------|---------|
| `GET /api/health` | Liveness (public on resume-first and full prod) |
| `GET /api/ready` | MongoDB and Redis readiness; Redis memory warnings. In-container on both cuts. Public only on full `make prod`; resume-first nginx returns 404 |

Success: long-running services `running` / healthy (`mongodb`, `redis`, `server`, `nginx` on `prod-resume`); `migrate` and `client` exited 0; health checks return HTTP 200.

## 6. Day-2 ops

**Why:** Bare `make logs` / `make down` use default compose files and **omit** `docker-compose.prod.yml`. Prefer explicit `-f` for prod.

```bash
# Logs (follow)
docker compose -f docker-compose.prod.yml logs -f
docker compose -f docker-compose.prod.yml logs -f server nginx

# Stop (keeps volumes)
docker compose -f docker-compose.prod.yml down

# Rebuild and restart after image/code changes
make prod-live
# tunnel without the ecosystem overlay:
make prod-resume-tunnel
# or Cloudflare overlay:
make prod-resume-cloudflare
```

Exec into a service:

```bash
docker compose -f docker-compose.prod.yml exec server sh
```

Backups and restore: [Backup & restore](/operations/backup-restore). Migrations detail: [Database](/operations/database).

## 7. Optional add-ons

| Add-on | How | Needs |
|--------|-----|-------|
| AI search | Env flags below + `make reindex-search` | `GROQ_API_KEY` |
| Cloudflare origin TLS | `make prod-resume-cloudflare` / `make prod-cloudflare` | Origin cert under `deploy/cloudflare/` — see [Cloudflare](/operations/cloudflare) |

### AI search in production

Set in `.env`:

- `AI_SEARCH_ENABLED=true`
- `GROQ_API_KEY=...`
- `VITE_AI_SEARCH_ENABLED=true` (UI only; rebuild client)

Run `make reindex-search` after deploy or schema changes.

### Firebase Analytics in production

Google Analytics is Firebase Analytics in this repo (no separate gtag.js / GTM stack). Client code already loads it after the cookie banner’s Analytics category is accepted.

1. In host `.env` (never commit these values), set:
   - `VITE_FIREBASE_ENABLED=true`
   - `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, `VITE_FIREBASE_PROJECT_ID`, `VITE_FIREBASE_APP_ID`, `VITE_FIREBASE_MEASUREMENT_ID`
2. Rebuild the client so Vite bakes the IDs into the SPA: `make prod`, `make prod-resume`, or `make prod-resume-cloudflare` (same `VITE_FIREBASE_*` build args on the `client` service).
3. Visitors must accept the Analytics cookie category; reject keeps collection off.
4. Prod CSP already allows Google Tag Manager / Analytics / Firebase hosts ([`security_headers.prod.conf`](../../nginx/security_headers.prod.conf)).

## 8. Resume-first cut

**Why:** Publish `/` (portfolio page + printable CV) behind Cloudflare without opening news, tools, auth, or media shares.

**23.12.2026:** Public production stays on this cut. Local/dev remains the full site. Re-open a public tool only after `/tool-pass <slug>` cleanup; do not promote `make prod-cloudflare` as a batch.

```bash
make prod-live                # live VPS: tunnel loopback + ecosystem-internal overlay
make prod-resume-tunnel       # recommended multi-project VPS (behind cloudflared on 127.0.0.1:8080)
make prod-resume
make prod-resume-cloudflare
```

| Piece | Behavior |
|-------|----------|
| SPA | `VITE_PUBLIC_SURFACE=resume` — nav is portfolio only; router allows `/` and `/privacy`; other paths render the not-found page (Home + privacy only). Strictly read-only: `"send inquiry"` modal CTA and boot-time `/api/auth/me` session restore are disabled; direct contact chips remain. `/privacy` uses the resume-only register (theme, consent cookie, rate-limit IP) |
| Server SEO | `PUBLIC_SURFACE=resume` (set by `docker-compose.resume*.yml`) restricts `/sitemap.xml` to `/` and `/privacy` (skips news/tools/profile) and serves `/robots.txt` with `Disallow: /api` + `Sitemap: {BASE_URL}/sitemap.xml` without listing closed routes |
| nginx | [`locations.resume.conf`](../../nginx/locations.resume.conf) proxies `GET`/`HEAD` `/api/resume`, `/api/github/repos`, `/api/status/ecosystem`, `/api/status/portfolio-tools`, `/api/health`, `/robots.txt`, and `/sitemap.xml`. `/og/`, `/amp`, other `/api/*`, `/s/`, `/f/`, `/media/` → custom [`404.html`](../../client/public/404.html) with status 404 |
| Headers | Still mounts [`security_headers.prod.conf`](../../nginx/security_headers.prod.conf) + HSTS (same as full prod) |
| Services | `mongodb`, `redis`, `migrate`, `server`, `client`, `nginx` — 4 long-running containers, no `todobot` |
| Database | MongoDB (`PRIMARY_DATABASE=mongodb`) |
| Host ports | Tunnel / live VPS: nginx publishes `127.0.0.1:8080` only. Direct origin: nginx publishes `80` (and `443` with Cloudflare). Do not publish `:8000` |

**Errors and logs on this cut:** Closed paths 404 at nginx, so they never reach the API and do not create app-log lines. `/api/health` stays in `PROBE_LOG_SKIP_PATHS`. `LOG_REQUEST_BODIES` stays false in production. Proxied resume routes keep JSON `{"detail": ...}` from the API handlers in [`main.py`](../../server/app/main.py); unhandled exceptions still log to stderr/Sentry with a generic 500 body. The static edge 404 does not echo the request URI. Day-to-day retention: [Logging](/operations/logging).

Config test only (no VPS required):

```bash
make prod-resume-nginx-test
```

### Go-live checklist (VPS + Cloudflare)

Use this checklist when provisioning the VPS and domain for the first CV-only cut (`make prod-resume-cloudflare`):

1. **Host & firewall:** Install Docker Engine + Compose v2; lock UFW/firewall to SSH from your admin IP and ports `80`/`443` from Cloudflare IP ranges only (see [Cloudflare](/operations/cloudflare)).
2. **Checkout & `.env`:** Check out `main` on the VPS, copy `.env.example` to `.env`, and set minimal V1 production values:
   ```bash
   APP_ENV=production
   BASE_URL=https://your-domain
   VITE_PUBLIC_ORIGIN=https://your-domain
   CORS_ORIGINS=https://your-domain
   JWT_SECRET=<32+ random chars>
   FERNET_SECRET=<32+ distinct random chars>
   MONGODB_PASSWORD=<16+ random chars>
   REDIS_PASSWORD=<16+ random chars>
   RUN_MIGRATIONS=false
   RUN_SEED=false
   UNTRUSTED_URL_TOOLS_ENABLED=false
   LOG_REQUEST_BODIES=false
   SENTRY_ENABLED=true
   SERVER_SENTRY_DSN=https://<key>@<org>.ingest.sentry.io/<project>
   SERVER_SENTRY_RELEASE=<git-sha-or-tag>
   VITE_SENTRY_ENABLED=true
   VITE_CLIENT_SENTRY_DSN=https://<key>@<org>.ingest.sentry.io/<project>
   VITE_CLIENT_SENTRY_RELEASE=<git-sha-or-tag>
   VITE_FIREBASE_ENABLED=true
   VITE_FIREBASE_API_KEY=<firebase-api-key>
   VITE_FIREBASE_AUTH_DOMAIN=<project>.firebaseapp.com
   VITE_FIREBASE_PROJECT_ID=<project-id>
   VITE_FIREBASE_APP_ID=<app-id>
   VITE_FIREBASE_MEASUREMENT_ID=G-XXXXXXXXXX
   GITHUB_PUBLIC_USERNAME=GlebLOrange
   # Phase 2 telemetry & tools control: attach server to external `ecosystem-internal` via
   # `-f docker-compose.ecosystem.yml` (recommended) -> http://swarm-board:8787/api/public/...,
   # or use http://host.docker.internal:8787/api/public/... via server.extra_hosts.
   SWARM_BOARD_STATUS_URL=
   SWARM_BOARD_TOOLS_URL=
   ```
3. **Cloudflare DNS & Origin TLS:** Create proxied `A`/`AAAA` (`@`) and `CNAME` (`www`) records, set `SSL/TLS` mode to **`Full (strict)`**, generate a Cloudflare Origin Certificate, and save it on the host (`chmod 600 deploy/cloudflare/origin.pem deploy/cloudflare/origin.key`).
4. **Boot & verify:**
   ```bash
   make prod-resume-nginx-test
   make prod-resume-cloudflare
   docker compose -f docker-compose.prod.yml ps

   # Expected 200s
   curl -sSI https://your-domain/ | head -n 20
   curl -sSf https://your-domain/api/health
   curl -sSf https://your-domain/api/resume | head -c 300
   curl -sSf https://your-domain/api/github/repos | head -c 300
   curl -sSf https://your-domain/robots.txt
   curl -sSf https://your-domain/sitemap.xml

   # Expected 404s (closed surface)
   for p in /api/feedback /api/auth/me /api/ready /api/news /og/news/test /amp /s/x /f/x /media/x; do
     printf "%-20s -> " "$p"
     curl -s -o /dev/null -w "%{http_code}\n" "https://your-domain${p}"
   done
   ```
5. **Browser check:** Open `https://your-domain/` and `https://your-domain/privacy` in DevTools — confirm zero 404 network calls on load, no `"send inquiry"` button, working Email/LinkedIn/GitHub/Telegram chips, working `download CV` print dialog, and `NotFoundPage` on `/tools` or `/login`.

---

## GitHub deploy to the VPS

After a gated **`dev` → `main`** merge (or **Actions → deploy-pro → Run workflow** on `main`), [`.github/workflows/deploy-pro.yml`](../../.github/workflows/deploy-pro.yml) fast-forwards the production checkout and rebuilds the live stack.

| Step | Where | What it does |
|------|--------|----------------|
| `main-gate` | `ubuntu-latest` | Same gate as other `main` automation. The VPS runner does not need a `gh` token. |
| `deploy` | `[self-hosted, linux, pro]` | Runs only when `github.ref == 'refs/heads/main'`. Checks out the workflow commit, then runs [`scripts/deploy-pro.sh`](../../scripts/deploy-pro.sh). |

Workflow defaults: top-level `permissions: {}`; deploy job `contents: read`; concurrency group `deploy-pro` with `cancel-in-progress: false`.

[`scripts/deploy-pro.sh`](../../scripts/deploy-pro.sh) runs only in `/home/deploy/apps/portfolio-glorng`. It refuses a dirty tree and any branch other than `main`, then `git fetch origin main` and `git merge --ff-only origin/main`. It does not reset, stash, or edit `.env`, Docker volumes, or `~/projects/db`. After the pull it runs `make prod-live` and probes `curl -sf http://127.0.0.1:8080/api/health`.

```bash
bash scripts/deploy-pro.sh --self-check
```

`--self-check` exercises the refuse paths in a temporary git repo. It does not deploy.

Until a repo-level self-hosted runner labeled `pro` is online on the VPS, the deploy job stays queued and production stays on the manual `make prod-live` path. Runner registration is operator-owned and stays off git.

---

## GitHub publish (mirror + GHCR)

After each successful **CI** run on **`main`**, [`.github/workflows/publish.yml`](../../.github/workflows/publish.yml) runs automatically:

| Job | What it does |
|-----|----------------|
| `mirror-bitbucket` | Pushes the same commit as GitHub `main` to Bitbucket (`refs/heads/main`). Skipped with a log line if secrets are missing. |
| `publish-server-image` | Builds [`server/Dockerfile`](../../server/Dockerfile) target `production` and pushes to GHCR. |

**Git:** Pull requests and reviews stay on GitHub only; Bitbucket is a backup mirror of `main`, not a second PR target.

**Images:** One image covers `server`, `migrate`, and `todobot` in prod (same Dockerfile). Tags:

- `ghcr.io/gleblorange/portfolio-glorng-server:<git-sha>`
- `ghcr.io/gleblorange/portfolio-glorng-server:main`

The client SPA is not published to GHCR (Firebase build args come from host `.env` at `make prod` / `make prod-live`). **Live production rebuilds from the git checkout with `make prod-live`** unless you later point Compose at these tags.

**One-time GitHub Actions secrets** (repo **Settings → Secrets and variables → Actions**):

| Secret | Value |
|--------|-------|
| `BITBUCKET_REPO` | Bitbucket slug `workspace/repository` (no `.git`) |
| `BITBUCKET_TOKEN` | Bitbucket repository access token with **repository write** |

---

## Sentry releases (optional CI)

Client sourcemap upload is gated on GitHub Actions secrets (workflow [`sentry-release.yml`](../../.github/workflows/sentry-release.yml)):

| Secret / env | Purpose |
|--------------|---------|
| `SENTRY_AUTH_TOKEN` | Auth for `@sentry/vite-plugin` (required to run the job) |
| `SENTRY_ORG` / `SENTRY_PROJECT` | Sentry org and project slugs |
| `VITE_CLIENT_SENTRY_DSN` | Runtime DSN (build-time Vite env on the deploy host, not the upload token) |
| `SERVER_SENTRY_DSN` | Server/scheduler DSN on the API host |
| `SERVER_SENTRY_RELEASE` / `VITE_CLIENT_SENTRY_RELEASE` | Same release string on client build and server so events group |

The workflow triggers on `v*` tags and manual **Actions → sentry-release → Run workflow**, gated by `secrets.SENTRY_AUTH_TOKEN != ''`. Without `SENTRY_AUTH_TOKEN`, the job stays skipped cleanly. For runtime error capture on the VPS, `docker-compose.prod.yml` forwards `VITE_SENTRY_ENABLED`, `VITE_CLIENT_SENTRY_DSN`, and `VITE_CLIENT_SENTRY_RELEASE` into the `client` Docker build (gated behind the Analytics/Error cookie consent banner).

## Staging manual checks (P3)

Not automated in CI — run after deploy when credentials are available:

- Embedded scheduler firing in `todobot` (full prod)
- Telegram bot E2E (`app/todobot/`)
- Live Sentry — deliberate 500 in staging
- Stripe live mode (test mode in CI)

Full tier matrix: [Testing — P3](/reference/testing#p3-staging-manual-deferred-from-ci).

## Related

- [Database](/operations/database) — migrations and seeds
- [Logging](/operations/logging) — audit trail vs app logs
- [Backup & restore](/operations/backup-restore)
- [Cloudflare](/operations/cloudflare)
- [Security](/reference/security)
- [DevOps checklist](/operations/devops-checklist)
