# ADR 0003: Ecosystem boundaries — CV website & demo tools only

- **Status:** Accepted
- **Date:** 2026-12-25

## Context

`portfolio-glorng` evolved into a combined public CV site, interactive tool showcase, private admin panel (`/admin/*` for audit logs, app logs, DB maintenance, feedback, and news sources), host DB backup runner (`scripts/db_maintenance.sh`), and personal Telegram `todobot` + expenses/calendar scheduler.

Meanwhile, two dedicated sibling repositories now exist with clearer responsibilities:

- **`config`** (`~/projects/config`) — private canonical source of truth for machine settings, agent templates/overlays, GitHub/command policies, and desired-state catalogs (`catalog/`).
- **`swarm-board`** (`~/projects/swarm-board`) — private loopback-only control center managing services, logs, audits, backups (`~/projects/db`), personal tasks/calendar, and marketplace sync.

Keeping admin ops, log/audit viewers, backup orchestration, tool-flag administration, and personal bot workflows inside a public-facing portfolio repo blurs trust boundaries, duplicates operational surfaces, and increases maintenance overhead on the CV site.

## Decision

Narrow **`portfolio-glorng`** strictly to a **public CV / resume website with curated interactive demo tools**, and enforce a clean three-repository contract (canonical copy in `config/docs/designs/ecosystem-boundaries.md`):

1. **`config` (`~/projects/config`)** owns all declarative desired-state settings, including modular GitOps catalogs:
   - `catalog/services.yaml` & `catalog/monitoring.json`
   - `catalog/portfolio-tools.yaml` (desired public surface `resume | showcase` and per-demo-tool enablement flags)
   - `catalog/backups.yaml` (desired backup targets, schedules, assets, and retention policies)
   - `catalog/audit.yaml` (desired audit/log retention, drift checks, alert rules, and public-API strip fields)
2. **`swarm-board` (`~/projects/swarm-board`)** owns all operational and personal control-center surfaces:
   - Service monitoring & GitOps on/off/restart
   - Fleet log viewer and auditor (superseding `portfolio-glorng` `/admin/app-logs` and `/admin/audit-logs`)
   - Portfolio demo-tools control via GitOps edits to `config/catalog/portfolio-tools.yaml`, exposed read-only to `portfolio-glorng` over sanitized `GET /api/public/portfolio-tools` (alongside `GET /api/public/status`)
   - Backup orchestration and verification into `~/projects/db/` (superseding `portfolio-glorng` `/admin/db-maintenance` and host backup cron ownership)
   - Personal tasks/calendar and ops notifications
3. **`portfolio-glorng` (`~/projects/portfolio-glorng`)** owns only the public CV/resume and curated demo tools (`calculator`, `password-generator`, `qr-generator`, `weather`, `url-shortener`, `recipes`, public `news` showcase). It consumes only sanitized `swarm-board` `/api/public/*` endpoints and falls back safely to resume-only mode if unreachable.
4. **Telegram `todobot` & personal expenses** move out of `portfolio-glorng` — either extracted into a standalone sibling bot repository registered in `config/catalog/services.yaml`, or retired once `swarm-board` Tasks/Calendar covers personal needs.

## Consequences

- **Positive outcomes:** Smaller public attack surface for `portfolio-glorng`; single source of truth for desired settings in `config`; unified operational home in `swarm-board`; strict 3-tier workspace isolation (`config` isolated, `portfolio-glorng` self + `config` RO, `swarm-board` fleet RW ceiling).
- **Guardrails (effective immediately):** Do **not** add new admin ops, audit/log viewers, backup runners, or personal bot/expense features to `portfolio-glorng`. Existing `/admin/*`, `scripts/db_maintenance.sh`, and `todobot` code are **transitional/deprecated** until extracted or removed.
- **Phased follow-up work:**
  - **Phase 1 (Complete):** Policies, catalog schemas (`portfolio-tools`, `backups`, `audit`), agent overlays/rules/commands, ADR 0003, and cross-repo doc alignment.
  - **Phase 2 (`swarm-board` runtime):** Implement catalog loaders/GitOps writers for `portfolio-tools.yaml`, `backups.yaml`, and `audit.yaml`; add `GET /api/public/portfolio-tools`; build Tools Control, Auditor, and Backup views/endpoints.
  - **Phase 3 (`portfolio-glorng` slimming):** Consume `GET /api/public/portfolio-tools` with safe resume-only fallback; remove deprecated `/admin/*` ops (`audit`, `app-logs`, `db-maintenance`, `feedback`/`news` admin) and local backup UI.
  - **Phase 4 (`todobot` & `expenses`):** Extract `todobot` + expenses into a standalone bot repo or formally archive them.
