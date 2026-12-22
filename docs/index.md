---
layout: home

hero:
  name: Gleb.Y
  text: Portfolio & Personal Platform
  tagline: FastAPI + Vue 3 + MongoDB + Redis — shared domain services powering the public site, admin panel, Telegram todobot, and background workers.
  image:
    src: /brand/gy-logo-512.png
    alt: Gleb.Y
  actions:
    - theme: brand
      text: Getting started
      link: /guide/getting-started
    - theme: alt
      text: Architecture
      link: /guide/architecture
    - theme: alt
      text: API endpoints
      link: /generated/api-endpoints
    - theme: alt
      text: GitHub
      link: https://github.com/GlebLOrange/portfolio-glorng

features:
  - title: Guide & Local Dev
    details: First-time .env setup, lite/full Docker modes, frontend design system, and branch workflow.
    link: /guide/getting-started
    linkText: Open guide
  - title: System Architecture
    details: Module-as-service layout, Nginx routing, MongoDB + Redis stores, and request hardening pipeline.
    link: /guide/architecture
    linkText: Read architecture
  - title: Operations & Rollout
    details: Production Docker Compose, resume-first cut, Cloudflare TLS, backups, restore drills, and CI gates.
    link: /operations/deployment
    linkText: View runbooks
  - title: API & Generated Catalog
    details: Auto-generated OpenAPI endpoint table (140 operations), platform registry inventory, and raw openapi.json.
    link: /reference/api-tools
    linkText: Browse API docs
  - title: Security & ADRs
    details: Auth, capability gates, rate limiting, input sanitization, risk register, and architecture decision records.
    link: /reference/security
    linkText: Review security
  - title: Specs & Agent Workflow
    details: Handbook structure, roadmap specs, and repo entry maps for Cursor, Claude, and Antigravity.
    link: /specs/handbook-structure
    linkText: Read specs
---

## Quick reference

Machine settings and agent templates come from `config` (desired run state is a catalog row there). The control-center UI is `swarm-board`; this site surfaces only sanitized live ecosystem status (`/api/status/ecosystem`), never internal hostnames, private probes, or action history.

### Browse locally

```bash
make docs-generate   # OpenAPI + architecture inventory into docs/generated/ and docs/public/
make docs-dev        # http://localhost:5173 (runs generate first)
make docs-build      # static output in docs/.vitepress/dist
```

### Repository layout

```
server/    FastAPI backend (:8000)
client/    Vue 3 frontend (:3000)
nginx/     Reverse proxy (:80)
docs/      This handbook (VitePress)
scripts/   Doc generation, DB maintenance, ops & CI helpers
deploy/    Production deployment assets
```

For AI agents: [AGENTS.md](https://github.com/GlebLOrange/portfolio-glorng/blob/main/AGENTS.md) (entry map), [CODING_STANDARDS.md](https://github.com/GlebLOrange/portfolio-glorng/blob/main/CODING_STANDARDS.md) (skill index), [Cloud VM](/operations/cloud-vm).
