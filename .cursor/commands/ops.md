# Ops (local CV/demo stacks — transitional DB/backup/bot targets)

Run existing Make targets for local stacks. Do **not** invent shell logic, Compose flags, or new scripts.

> **Transition notice (ADR 0003):** `portfolio-glorng` is narrowing strictly to a public CV website + curated demo tools. Fleet backups (`backup`, `maintenance`, `backup-install`, `pull-prod`), log rotation (`logs-rotate`), admin DB jobs (`cleanup`, `seed`, `sync`), and `todobot` (`bot`, `bot-logs`) are **transitional / deprecated here** and are migrating to `swarm-board` (`/ops` + `config/catalog/backups.yaml`) or a standalone bot service. Existing Make targets remain callable below until Phase 2/3 code migration lands.

User request (after the command):

```text
$ARGUMENTS
```

Treat `$ARGUMENTS` as **one** name (first word only). Empty or unknown: print the menu below and stop. Do not guess.

## Rules

- Work from the **repo root** only.
- Do **not** edit application code, `.env`, Docker Compose files, or Makefile targets.
- Do **not** add Compose flags or wrap Make in custom scripts.
- Do **not** run tests.
- Do **not** commit, push, or open a PR.
- Map only the names listed below to Make targets (except `maintain` → follow [`.cursor/commands/maintain.md`](maintain.md)). Anything else → menu and stop.

## Menu (print when empty / unknown)

```text
/ops <name>

Core local CV / demo dev (background terminal; report URL; do not wait for exit):
  dev | lite     → make dev          (Vite: /ops client)
  client         → make dev-lite-client
  docker         → make dev-docker
  rebuild        → make rebuild
  ultra-infra    → make dev-ultra-lite-infra
  ultra-server   → make dev-ultra-lite-server
  logs           → make logs

Transitional / deprecated start targets (migrating to swarm-board / standalone bot):
  search         → make dev-search
  postgres       → make dev-postgres
  worker         → make dev-worker
  bot            → make dev-bot
  full           → make dev-full
  bot-logs       → make bot-logs

One-shot (wait; report success or error; marked [transitional] are moving to swarm-board):
  db-init | migrate → make db-init
  db-check       → make db-check
  db-current     → make db-current
  maintain       → follow /maintain repo preflight checklist
  backup         → make backup       [transitional → swarm-board + config/catalog/backups.yaml]
  maintenance    → make maintenance  [transitional → swarm-board backup stale check]
  sync           → make sync         [transitional → swarm-board calendar/tasks]
  cleanup        → make cleanup      [transitional → swarm-board]
  logs-rotate    → make logs-rotate  [transitional → swarm-board]
  seed           → make seed-db      [transitional → dev seed only]
  reindex        → make reindex-search [transitional]

Ask once before running (destructive / prod):
  down           → make down
  reset          → make db-reset     (drops volumes)
  downgrade      → make db-downgrade
  backup-install → make backup-install  [transitional → swarm-board] (writes cron)
  pull-prod      → make db-pull-prod    [transitional → swarm-board] (do not set CONFIRM_PROD_PULL unless user confirmed)
  docker-maintain → make docker-maintain  (prune containers/images/build cache; no volumes)
  update         → make update       (compose pull + up --build; OPS_STACK=lite|prod)
  prod           → make prod
  prod-cloudflare → make prod-cloudflare
```

## Start (background)

For these names, run the Make target in a **background** terminal. Report the relevant URL from docs (e.g. http://localhost, http://localhost:3000, API docs). Do **not** wait for the process to exit.

| Name | Command | Note |
|------|---------|------|
| `dev`, `lite` | `make dev` | After start, say Vite needs a second `/ops client` |
| `client` | `make dev-lite-client` | |
| `docker` | `make dev-docker` | |
| `search` | `make dev-search` | Transitional |
| `postgres` | `make dev-postgres` | Transitional |
| `worker` | `make dev-worker` | Transitional |
| `bot` | `make dev-bot` | Transitional → standalone bot / retire |
| `full` | `make dev-full` | Transitional |
| `rebuild` | `make rebuild` | |
| `ultra-infra` | `make dev-ultra-lite-infra` | |
| `ultra-server` | `make dev-ultra-lite-server` | |
| `logs` | `make logs` | Fleet log viewer lives in `swarm-board` |
| `bot-logs` | `make bot-logs` | Transitional |

## One-shot (wait)

Run, wait for exit, then report success or the error output.

| Name | Command | Note |
|------|---------|------|
| `backup` | `make backup` | Transitional → `swarm-board` + `config/catalog/backups.yaml` |
| `maintenance` | `make maintenance` | Transitional → `swarm-board` stale check |
| `sync` | `make sync` | Transitional → `swarm-board` Tasks/Calendar |
| `cleanup` | `make cleanup` | Transitional → `swarm-board` |
| `logs-rotate` | `make logs-rotate` | Transitional → `swarm-board` |
| `db-init`, `migrate` | `make db-init` | |
| `seed` | `make seed-db` | Transitional dev seed |
| `reindex` | `make reindex-search` | Transitional |
| `db-check` | `make db-check` | |
| `db-current` | `make db-current` | |
| `maintain` | follow `/maintain` | Repo preflight checklist |

## Confirm once (destructive / prod)

Ask the user once. Run only after an explicit yes.

| Name | Command | Warn |
|------|---------|------|
| `down` | `make down` | Stops containers |
| `reset` | `make db-reset` | Drops volumes |
| `downgrade` | `make db-downgrade` | Alembic -1 |
| `backup-install` | `make backup-install` | Transitional → `swarm-board`; writes crontab |
| `pull-prod` | `make db-pull-prod` | Transitional → `swarm-board`; do **not** set `CONFIRM_PROD_PULL` unless the user just confirmed |
| `docker-maintain` | `make docker-maintain` | Prunes stopped containers, dangling images, build cache; never volumes |
| `update` | `make update` | Pull + recreate (`OPS_STACK=lite` default or `prod`); short blip |
| `prod` | `make prod` | Production compose |
| `prod-cloudflare` | `make prod-cloudflare` | Production + Cloudflare overlay |

## Final message

```text
## Ops result
- Name: …
- Command: …
- Status: started (background) | ok | failed | cancelled | menu
- Notes: …
```
