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

### Phase 2 — Ecosystem telemetry & controlled full-stack rollout

- Deploy `swarm-board` loopback-only on the VPS and wire `SWARM_BOARD_STATUS_URL` over an internal Docker network / `host-gateway` for live `/api/status/ecosystem`.
- Promote `make prod-resume-cloudflare` → `make prod-cloudflare` in controlled waves:
  - **2a (public showcase):** `/news` (+ `/og/news/{slug}`), safe `/tools` utilities, feedback, opt-in Firebase Analytics after consent. Tools stay closed on the resume cut until each slug finishes `/tool-pass`.
  - **2b (personal ops):** admin panel, `todobot` + embedded scheduler (tasks, reminders, Google Calendar sync), expenses, production SMTP email, optional Groq AI search (`make reindex-search`).
- Keep `UNTRUSTED_URL_TOOLS_ENABLED=false` on the public internet.
- Execute P3 manual staging checks ([Deployment](/operations/deployment#staging-manual-checks-p3)): embedded scheduler firing, Telegram E2E, live Sentry, Stripe live mode.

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
