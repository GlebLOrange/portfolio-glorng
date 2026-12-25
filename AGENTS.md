# AGENTS.md

Dispatch only. Do not put bootstrap recipes, ports, or skill bodies here.

Scope: **`portfolio-glorng` is a public CV website with curated interactive demo tools only.** Fleet auditing, log viewers, DB backup orchestration, demo-tool flag administration, and personal tasks/calendar belong in `swarm-board` (`~/projects/swarm-board`) backed by `config` (`~/projects/config/catalog/`). See [`docs/adr/0003-ecosystem-boundaries-cv-and-demo-tools.md`](docs/adr/0003-ecosystem-boundaries-cv-and-demo-tools.md).

Shared entry for Cursor, Antigravity, Claude, and Gemini. Skills and rules stay under [`.cursor/`](.cursor/); Antigravity and Claude reach them through [`.agents/`](.agents/) and [`.claude/`](.claude/) (symlinks and activation files).

| Before you… | Read |
|-------------|------|
| Edit application code | [`CODING_STANDARDS.md`](CODING_STANDARDS.md) |
| Change FastAPI routes, schemas, or OpenAPI docs | [`docs/guide/contributing.md`](docs/guide/contributing.md), [`scripts/generate_docs.py`](scripts/generate_docs.py); regenerate documented API artifacts rather than editing generated outputs |
| Change a client–server API path or contract | [`.cursor/skills/client-server/SKILL.md`](.cursor/skills/client-server/SKILL.md), [`.cursor/skills/python-fast-api/SKILL.md`](.cursor/skills/python-fast-api/SKILL.md) |
| Edit FastAPI routes, services, or schemas | [`.cursor/skills/python-fast-api/SKILL.md`](.cursor/skills/python-fast-api/SKILL.md) |
| Change Vue UI layout, styling, motion, forms, or accessibility | [`.cursor/skills/client-ui/SKILL.md`](.cursor/skills/client-ui/SKILL.md), [`.cursor/skills/vue/SKILL.md`](.cursor/skills/vue/SKILL.md) |
| Set up env, run services, or run checks | [`docs/guide/getting-started.md`](docs/guide/getting-started.md), [`docs/guide/contributing.md`](docs/guide/contributing.md), [`README.md`](README.md); avoid routine test suites during development unless requested or risk/milestone warrants them |
| Start a local stack (legacy DB/backup/bot targets are transitional → `swarm-board`) | [`.cursor/commands/ops.md`](.cursor/commands/ops.md) (`/ops`); repo preflight [`.cursor/commands/maintain.md`](.cursor/commands/maintain.md) (`/maintain`) |
| Clean one demo tool page before enabling it via `config/catalog/portfolio-tools.yaml` | [`.cursor/commands/tool-pass.md`](.cursor/commands/tool-pass.md) (`/tool-pass`) |
| Use Docker on a Cursor Cloud VM | [`docs/operations/cloud-vm.md`](docs/operations/cloud-vm.md) |

Personas: [`.cursor/agents/README.md`](.cursor/agents/README.md). Orchestration: [`.cursor/commands/task-loop.md`](.cursor/commands/task-loop.md).

Gortex code areas: `analyze(operation:"communities")` or [`.cursor/references/gortex-communities.md`](.cursor/references/gortex-communities.md).

Gemini: tooling (Gortex MCP + hooks) lives in [`.gemini/settings.json`](.gemini/settings.json); `GEMINI.md` and `CLAUDE.md` only point here — edit this file, not them.
