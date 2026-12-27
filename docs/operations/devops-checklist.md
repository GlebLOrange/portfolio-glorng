# DevOps checklist

Inspection snapshot of edge, CI, backups, logging, and observability for this repo. Operator-owned items live on the VPS or SaaS dashboards; deferred items are intentional, not forgotten.

## GitHub / CI/CD triggers

Pull requests into `dev` run `branch-policy`, `env-leak-guard`, and fast path-filtered checks in [`ci.yml`](../../.github/workflows/ci.yml) (`drift`, plus `backend` ruff/mypy and `frontend` lint/format/`build:check` when those paths change). Heavy builds, unit/Redis suites, security scans, OSSAR, and Docs Pages run **only** after a merge from `dev` into `main` (fallback: any push to `main` if `dev` is missing). See [`.github/scripts/main_gate.sh`](../../.github/scripts/main_gate.sh).

| Area | Current posture |
|------|-----------------|
| **PR into `dev`** | Runs [`branch-policy`](../../.github/workflows/branch-policy.yml), [`env-leak-guard`](../../.github/workflows/env-leak-guard.yml), and fast path-filtered [`ci.yml`](../../.github/workflows/ci.yml) (`ci-ok`). |
| **PR into `main`** | Requires head branch **`dev`** via [`branch-policy`](../../.github/workflows/branch-policy.yml) and `env-leak-guard` (ruleset `main`). |
| **Rulesets** `dev` / `main` | **Active** (declared in `config/catalog/github-policies.json`): PR required, no deletion/force-push on `main`, `env-leak-guard` + `branch-policy` required. |
| **CI** [`ci.yml`](../../.github/workflows/ci.yml) | PR → `dev` (fast path-filtered lint/format/build) + push to `main` (post `main-gate`) / `workflow_dispatch` → full lint, build, Docker build, unit + redis (`nightly` via `workflow_call`), aggregator **`ci-ok`**. |
| **Security** [`security.yml`](../../.github/workflows/security.yml) | Same main-gate push: gitleaks always; pip/npm audit when lockfiles change. |
| **OSSAR** [`ossar.yml`](../../.github/workflows/ossar.yml) | Same main-gate push. |
| **Docs Pages** [`docs-pages.yml`](../../.github/workflows/docs-pages.yml) | Same main-gate push, path-filtered. |
| **Publish** [`publish.yml`](../../.github/workflows/publish.yml) | After a completed `ci` run on `main` only if job **`ci-ok`** conclusion is `success` (skipped gates do not publish). |
| **ci-extended / pre-release** | `workflow_call` only; nothing calls them today (no Run button). |
| **Sentry release** [`sentry-release.yml`](../../.github/workflows/sentry-release.yml) | **Enabled** on `v*` tags + `workflow_dispatch`; step-gated on `SENTRY_AUTH_TOKEN` (skips cleanly when unset; defaults to EU Sentry `https://de.sentry.io/`). |
| **Dependabot** | Weekly PRs targeting `dev`; review/merge regularly. |
| **Actions token** | Top-level `permissions: {}` across workflows with least-privilege job-level grants only (`packages: write` on GHCR publish job only; `pages: write` on Pages deploy job only). |
| **Full CD to VPS** | Deferred — deploy remains operator-run (`make prod-resume-tunnel` + optional `docker-compose.ecosystem.yml`). |

Workflow inventory and local test tiers: [Testing](/reference/testing). Deploy runbook: [Deployment](/operations/deployment).

## Surface area

| Area | In-repo | Operator-owned | Deferred |
|------|---------|----------------|----------|
| **nginx** | Reverse proxy, SPA, API locations, prod CSP/HSTS ([`nginx/`](../../nginx/)) | Reload after cert/conf changes | — |
| **HTTPS** | Cloudflare overlay TLS ([`nginx.prod.cloudflare.conf`](../../nginx/nginx.prod.cloudflare.conf)); default prod is HTTP behind edge | Origin certs in `deploy/cloudflare/` | No certbot/ACME in-repo |
| **Cloudflare** | Real-IP restore, runbook ([Cloudflare](/operations/cloudflare)) | DNS, Full (strict), cache rules, host firewall allowlist | WAF rules only if abuse |
| **GitHub Actions** | CI/security/docs/OSSAR only after gated `dev` → `main` merge (see table above); Sentry sourcemap upload enabled when `SENTRY_AUTH_TOKEN` secret is set | Repo secrets (`SENTRY_*`); enable ruleset before production | Full CD to VPS |
| **Backups** | `make backup`, cron install (PATH/HOME), Mongo/Redis/media (+ optional Postgres), `BACKUP_OFFSITE_CMD` + `BACKUP_REQUIRE_OFFSITE`, `make restore-drill` (`glorng-drill`) | Cron on host, offsite target (no `rsync --delete`), restore drills | Managed object-storage product |
| **Hand-run ops** | [`scripts/ops_job.sh`](../../scripts/ops_job.sh) via Make: `backup`, `maintenance` (stale check), `sync`, `cleanup`, `logs-rotate`, `docker-maintain`, `update` (`OPS_STACK=lite` or `prod`); `make ops-self-check` | Run by hand; confirm before `update` / `docker-maintain` | Host cron for non-backup jobs |
| **Logging** | Quiet dev defaults (`LOG_REQUESTS=false`, persist `WARNING+`); prod request logs on; JSON Loguru stderr + optional Mongo/ES; prod `json-file` rotation; `make logs-rotate` truncates json-file logs | `docker logs` / host retention | Loki/Fluent Bit shipper |
| **EDOT / OTLP** | Opt-in `elastic-opentelemetry`; entrypoint wraps with `opentelemetry-instrument` when `OTEL_EXPORTER_OTLP_ENDPOINT` is set; Compose sets `OTEL_SERVICE_NAME` per process | Elastic managed OTLP or EDOT Collector + API key/headers | Leave endpoint empty in lite |
| **Prometheus** | — | — | Covered by EDOT OTLP metrics when configured; no separate scrape stack |
| **Grafana** | — | — | Use Elastic Observability + Sentry + logs |
| **Sentry** | Server + client SDKs; vite plugin when token set; optional [`sentry-release`](../../.github/workflows/sentry-release.yml) workflow | DSN + auth token secrets; release string alignment | Never add classic `elastic-apm` alongside EDOT; background job traces via EDOT when enabled |

## Quick links

- [Deployment](/operations/deployment)
- [Logging](/operations/logging)
- [Cloudflare](/operations/cloudflare)
- [Backup & restore](/operations/backup-restore)
- [Security](/reference/security)
- [Testing](/reference/testing)
- [Contributing](/guide/contributing)
