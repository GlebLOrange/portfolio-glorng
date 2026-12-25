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

## Phases

### Phase 0 — Green `main` & repo hygiene (pre-deploy unblock)

- Keep `ci-ok` green on `main` (formatting/lint + unit + redis + docker build) so `publish.yml` publishes fresh GHCR server images cleanly.
- Investigate and resolve failing `Dependabot Updates` runs.
- Prune merged `ai/*` branches and stale git worktrees.

### Phase 1 — V1 public launch (resume-first cut on VPS + Cloudflare)

- Provision VPS + UFW Cloudflare-only origin allowlist, DNS, `Full (strict)` TLS, and Origin Cert ([Deployment §8](/operations/deployment#8-resume-first-cut), [Cloudflare](/operations/cloudflare)).
- Boot `make prod-resume-cloudflare` with `SWARM_BOARD_STATUS_URL` unset for V1; verify edge `200` / `404` checks and browser smoke.
- Enable Day-2 ops before treating prod as live: offsite backups (`BACKUP_REQUIRE_OFFSITE=true`, `make backup-install`, `make restore-drill` — [Backup & restore](/operations/backup-restore)), plus optional Sentry release workflow ([DevOps checklist](/operations/devops-checklist)).

### Phase 2 — Ecosystem telemetry, tools control & boundary extraction (ADR 0003)

- Deploy `swarm-board` loopback-only on the VPS and wire `SWARM_BOARD_STATUS_URL` (and planned `SWARM_BOARD_TOOLS_URL` / `/api/public/portfolio-tools`) over an internal Docker network / `host-gateway`.
- **2a (public CV + demo tools showcase):** Govern surface mode (`resume | showcase`) and per-tool visibility from `config/catalog/portfolio-tools.yaml` via `swarm-board`. Demo tools (`calculator`, `password-generator`, `qr-generator`, `weather`, `url-shortener`, `recipes`, public `/news`) stay closed on the resume cut until each slug finishes `/tool-pass`.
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
