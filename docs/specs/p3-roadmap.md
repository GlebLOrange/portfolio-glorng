# Roadmap (current state)

**Status:** Active production & P3 roadmap (snapshot after P0–P2, [Platform hardening](/specs/platform-hardening), and the resume-first cut). Operational how-tos stay on [Deployment](/operations/deployment), [Cloudflare](/operations/cloudflare), [Backup & restore](/operations/backup-restore), and [DevOps checklist](/operations/devops-checklist). Live issue tracking: [Production roadmap (Project #5)](https://github.com/users/GlebLOrange/projects/5).

## Shipped (baseline)

| Item | Notes |
|------|-------|
| TS ~5.9 + green lint/tests/build | `client/package.json`; CI `VITE_PUBLIC_ORIGIN` |
| Chart entry preload guard + CSS budget | `client/scripts/check-entry-preloads.mjs`, `check-css-budget.mjs` ([Frontend CSS audit](/guide/frontend-css-audit)) |
| Platform hardening Phases 1–5 | Backups, JWT `sv` revocation, SSRF DNS checks, `defusedxml`, a11y ([Platform hardening](/specs/platform-hardening)) |
| News OG HTML + nginx bot routing | `/og/news/{slug}`, `nginx/social_preview_map.conf` |
| Shared expense catalog & home JSON-LD | `shared/expense_catalog.json`, `client/src/utils/pageSeo.ts`, `useRouteSeo.ts` |
| Resume-first production cut | `make prod-resume` / `make prod-resume-cloudflare`, `VITE_PUBLIC_SURFACE=resume`, `PUBLIC_SURFACE=resume` ([Deployment §8](/operations/deployment#8-resume-first-cut)) |
| Sanitized ecosystem status endpoint | `GET /api/status/ecosystem` consuming `swarm-board` `/api/public/status` (degrades cleanly when unset) |
| Sanitized portfolio-tools consumer (Phase 2 prep) | `GET /api/status/portfolio-tools` + `usePortfolioTools` consuming `SWARM_BOARD_TOOLS_URL` (`/api/public/portfolio-tools`, fails closed to `resume`) |

## Phases

### Phase 0 — Green `main` & repo hygiene (pre-deploy unblock)

- Keep `ci-ok` and `security` (`pip_audit`) green on `main` so `publish.yml` publishes fresh GHCR server images cleanly (Prettier drift, `ExpenseLayout.test.ts`, and `opentelemetry-api>=1.45.2` patched on `dev` — promote `dev` → `main` to green `main`).
- Investigate and resolve any failing `Dependabot Updates` runs.
- Prune merged local `ai/*` branches and stale git worktrees.

### Phase 1 — V1 public launch (resume-first cut on VPS + Cloudflare Tunnel)

- Cut over `gleblorange.online` from temporary Caddy DNS-only to `make prod-resume-tunnel` (`127.0.0.1:8080`) behind **`cloudflared`** on Hetzner (`5.222.193.46`): disable Caddy, close `:80`/`:443` in UFW (SSH from admin IP only), add tunnel Public Hostnames (`gleblorange.online`, `www` → `http://127.0.0.1:8080`) + Cache Rules ([Deployment §8](/operations/deployment#8-resume-first-cut), [Cloudflare](/operations/cloudflare#cloudflare-tunnel-cloudflared-multi-project-vps)).
- Enable production Sentry (`SERVER_SENTRY_DSN`, `VITE_CLIENT_SENTRY_DSN`, `VITE_CLIENT_SENTRY_RELEASE`, and GitHub `SENTRY_*` secrets for [`sentry-release.yml`](../../.github/workflows/sentry-release.yml)) and Firebase Analytics (`VITE_FIREBASE_ENABLED=true` + `VITE_FIREBASE_*` build args, gated behind cookie consent).
- Verify edge `200` / `404` checks (`cf-ray` present, no `via: 1.1 Caddy`, updated `hiring_note` and `/privacy` copy, direct VPS IP `:80`/`:443` blocked) and browser smoke.
- Enable Day-2 ops before treating prod as live: offsite backups (`BACKUP_REQUIRE_OFFSITE=true`, `make backup-install`, `make restore-drill` — [Backup & restore](/operations/backup-restore)).

### Phase 2 — Ecosystem telemetry, tools control & boundary extraction (ADR 0003)

- Deploy `swarm-board` loopback-only on the VPS, implement `GET /api/public/portfolio-tools` in `swarm-board`, and wire `SWARM_BOARD_STATUS_URL` + `SWARM_BOARD_TOOLS_URL` (via shared internal Docker network or `http://host.docker.internal:8787/api/public/*` using `server.extra_hosts`).
- **2a (public CV + demo tools showcase):** Govern surface mode (`resume | showcase`) and per-tool visibility from `config/catalog/portfolio-tools.yaml` via `swarm-board` → `GET /api/status/portfolio-tools`. Follow the waved rollout and UI/UX audit in [Tools production roadmap](/specs/tools-production-roadmap) (Wave 0 hybrid gating → Wave 1 `calculator`, `password-generator`, `qr-generator` → Wave 2 `weather` → Wave 3 `recipes`, `news` → Wave 4 `url-shortener`).
- **2b (extract non-CV ops per [ADR 0003](/adr/0003-ecosystem-boundaries-cv-and-demo-tools)):** Move admin ops (`audit`, `app-logs`, `db-maintenance`, `feedback`/`news` admin), backup orchestration (`config/catalog/backups.yaml` + `~/projects/db`), and personal tasks/calendar into **`swarm-board`**; extract Telegram `todobot` + personal expenses into a standalone sibling bot repo (or retire them) and remove those deprecated modules from `portfolio-glorng`.
- Keep `UNTRUSTED_URL_TOOLS_ENABLED=false` on the public internet.
- Execute remaining manual staging checks ([Deployment](/operations/deployment#staging-manual-checks-p3)) relevant to the public CV and demo tools (live Sentry, Stripe live mode).

### Phase 3 — Hiring-signal polish & P3 backlog (measure-driven)

| Item | Trigger / Notes |
|------|-----------------|
| Design & positioning pass | Align live `/` case studies, printable CV, and GitHub showcase with Python/FastAPI backend roles; verify prod Lighthouse / CWV |
| Route-level / admin CSS split | Only if prod LCP regresses after deploy ([Frontend CSS audit](/guide/frontend-css-audit)) |
| Platform catalog off entry | Decouple `PLATFORM_SERVICES` from lazy route chunks |
| Static prerender for `/`, `/news` | Only if search/social crawlers miss content after JSON-LD and `/og/news` |
| Backend performance debt | Shared `httpx.AsyncClient`, cursor/batch sweeps replacing `limit=10_000`, extra compound Mongo indexes ([Platform hardening](/specs/platform-hardening)) |
| Security CI maturity | CodeQL / Trivy / SBOM expansion once Dependabot cadence is clean |
| Firebase slimming | Already dynamic; optional backend-only Google auth |

### Phase 4 — Optional product bets (backlog only)

- [`agy-ai-tool`](/specs/agy-ai-tool) developer workbench (SQL→Mongo, cURL→SDK, regex/cron) — build only under a dedicated TASK if justified by hiring or personal use.

## Out of scope

- Full SSR framework migration
- Replacing Tailwind with per-page CSS modules
- Full automated CD to VPS (deploy remains operator-run)
