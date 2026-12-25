# DevOps checklist

Inspection snapshot of edge, CI, backups, logging, and observability for this repo. Operator-owned items live on the VPS or SaaS dashboards; deferred items are intentional, not forgotten.

## GitHub / CI/CD triggers

Tests, builds, and scans run **only** after a merge from protected `dev` into `main` (fallback: any push to `main` if `dev` is missing or unprotected). Other branches have no Actions automation for those jobs. See [`.github/scripts/main_gate.sh`](../../.github/scripts/main_gate.sh).

| Area | Current posture |
|------|-----------------|
| **PR into `main`** | Requires head branch **`dev`** via [`branch-policy`](../../.github/workflows/branch-policy.yml) (ruleset `main-2`). No lint/test/build on the PR. |
| **Ruleset** `main-protection` | **Active**: PR required, no force-push/delete. Does **not** require `gitleaks` or `ci-ok` on the PR (those run after merge). |
| **Rulesets** `dev-1` / `dev-2` | **Active**: protect `dev` from deletion and force-push. |
| **CI** [`ci.yml`](../../.github/workflows/ci.yml) | Push to `main` + main gate → lint, unit, build, redis (`nightly` via `workflow_call`), aggregator **`ci-ok`**. |
| **Security** [`security.yml`](../../.github/workflows/security.yml) | Same main-gate push: gitleaks always; pip/npm audit when lockfiles change. |
| **OSSAR** [`ossar.yml`](../../.github/workflows/ossar.yml) | Same main-gate push. |
| **Docs Pages** [`docs-pages.yml`](../../.github/workflows/docs-pages.yml) | Same main-gate push, path-filtered. |
| **Publish** [`publish.yml`](../../.github/workflows/publish.yml) | After a completed `ci` run on `main` only if job **`ci-ok`** conclusion is `success` (skipped gates do not publish). |
| **ci-extended / pre-release** | `workflow_call` only; nothing calls them today (no Run button). |
| **Sentry release** [`sentry-release.yml`](../../.github/workflows/sentry-release.yml) | **Enabled** on `v*` tags + `workflow_dispatch`; gated on `secrets.SENTRY_AUTH_TOKEN != ''` (skips cleanly until repo secrets are set). |
| **Dependabot** | Weekly PRs; review/merge regularly. |
| **Actions token** | Prefer `default_workflow_permissions=read`; do not let Actions approve PRs. |
| **Full CD to VPS** | Deferred — deploy remains operator-run (`make prod` / Cloudflare overlay). |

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
