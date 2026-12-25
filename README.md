# Gleb.Y — Developer Portfolio & Demo Tools

[![CI](https://github.com/GlebLOrange/portfolio-glorng/actions/workflows/ci.yml/badge.svg)](https://github.com/GlebLOrange/portfolio-glorng/actions/workflows/ci.yml)
[![Docs Pages](https://github.com/GlebLOrange/portfolio-glorng/actions/workflows/docs-pages.yml/badge.svg)](https://github.com/GlebLOrange/portfolio-glorng/actions/workflows/docs-pages.yml)
[![Security](https://github.com/GlebLOrange/portfolio-glorng/actions/workflows/security.yml/badge.svg)](https://github.com/GlebLOrange/portfolio-glorng/actions/workflows/security.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Minimal developer portfolio / CV website with curated interactive demo tools (Inter + zinc bento), built with FastAPI + Vue 3 + MongoDB + Redis and containerized with Docker. Per [ADR 0003](docs/adr/0003-ecosystem-boundaries-cv-and-demo-tools.md), legacy admin ops, DB backup UI, and Telegram `todobot` modules are transitional and scheduled for extraction to `swarm-board` / standalone services.

**Live handbook:** [gleblorange.github.io/portfolio-glorng](https://gleblorange.github.io/portfolio-glorng/)  
**Source:** [github.com/GlebLOrange/portfolio-glorng](https://github.com/GlebLOrange/portfolio-glorng)

> The published site above is the VitePress architecture handbook (GitHub Pages). The Vue + FastAPI app runs on a VPS — set `BASE_URL` / `VITE_PUBLIC_ORIGIN` to that HTTPS origin (OG tags + sitemap). First public cut: `make prod-resume` / `make prod-resume-cloudflare` (CV only). Full stack: `make prod`. See [Deployment](docs/operations/deployment.md#8-resume-first-cut) and the [Production roadmap](https://github.com/users/GlebLOrange/projects/5).

## Quick start

First-time setup (`.env`, lite stack, seed): [Getting started](docs/guide/getting-started.md).

```bash
make                 # local lite stack (MongoDB, Redis, API, Nginx)
make dev-lite-client # Vue 3 dev server → http://localhost:3000
make docs-dev        # local VitePress handbook → http://localhost:5173
```

## Screenshots

| Portfolio | Tools | Handbook |
|-----------|-------|----------|
| ![Portfolio hero](docs/public/screenshots/portfolio.png) | ![Public tools](docs/public/screenshots/tools.png) | ![Docs handbook](docs/public/screenshots/handbook.png) |

## Documentation

| Resource | Link |
|----------|------|
| **First-time setup** | [Getting started](docs/guide/getting-started.md) |
| **Handbook (published)** | [gleblorange.github.io/portfolio-glorng](https://gleblorange.github.io/portfolio-glorng/) |
| **Handbook (local)** | `make docs-dev` → [http://localhost:5173](http://localhost:5173) |
| **Handbook (source)** | [docs/index.md](docs/index.md) |
| **Dev modes / make targets** | [Development](docs/guide/development.md) |
| **API / OpenAPI** | [docs/reference/api-tools.md](docs/reference/api-tools.md) |
| **ADRs** | [docs/adr/](docs/adr/) |
| **Cursor / agents** | [AGENTS.md](AGENTS.md), [CODING_STANDARDS.md](CODING_STANDARDS.md) |

Topics: [architecture](docs/guide/architecture.md), [deployment](docs/operations/deployment.md), [API reference](docs/reference/api-tools.md), [configuration](docs/reference/configuration.md), [security](docs/reference/security.md).

After API or platform-registry changes, refresh generated docs: `make docs-generate`.

## Tech stack

- **Backend**: FastAPI, Motor (MongoDB), Redis, asyncio scheduler & in-process job queue
- **Frontend**: Vue 3, Vite, TypeScript, Tailwind CSS, Pinia
- **Proxy & Docs**: Nginx, VitePress
- **Tooling**: uv, Ruff, mypy, pytest, ESLint, Vitest, Playwright, Docker Compose

## Project structure

```
server/    FastAPI backend (:8000)
client/    Vue 3 frontend (:3000)
nginx/     Reverse proxy (:80)
docs/      VitePress handbook
scripts/   Doc generation, DB maintenance, ops & CI helpers
deploy/    Production deployment assets (Cloudflare origin TLS mounts)
```

## Related repositories

| Repo | Role |
| --- | --- |
| **This repo** | Public CV / resume website and curated interactive demo tools only ([ADR 0003](docs/adr/0003-ecosystem-boundaries-cv-and-demo-tools.md)). Legacy admin panel, DB maintenance UI, and Telegram `todobot` are transitional/deprecated pending extraction. |
| **config** (`~/projects/config`) | Private settings source of truth: machine settings, agent templates/overlays (`scripts/sync-repo.sh`), and desired fleet catalogs (`catalog/{services.yaml,monitoring.json,portfolio-tools.yaml,backups.yaml,audit.yaml}`). |
| **swarm-board** (`~/projects/swarm-board`) | Private loopback-only control center, auditor, log viewer, portfolio tools control, backup orchestrator (`~/projects/db`), and personal tasks/calendar. This site consumes only sanitized read-only `GET /api/public/*` (`/api/public/status` and planned `/api/public/portfolio-tools`) — never internal hostnames, private probes, or action history. |

## Branches

Feature branches use `ai/<short-kebab>` from **`dev`** (older remotes may still use `cursor/`). Open feature PRs with **base `dev`**. Agents do not open PRs into `main`; humans merge `dev` → `main` to ship. Details and local branch cleanup: [Contributing → Branch workflow](docs/guide/contributing.md#branch-workflow).

## License

MIT — see [LICENSE](LICENSE).
