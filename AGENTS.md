# AGENTS.md

Dispatch only. `portfolio-glorng` is a **public CV website + curated demo tools only** (ADR 0003); admin ops, logs/audits, backups, and tool flags belong in `swarm-board` + `config/catalog/`.

| Before you… | Read |
|---|---|
| Edit app code | [`CODING_STANDARDS.md`](CODING_STANDARDS.md) |
| Change FastAPI routes, schemas, or OpenAPI | [`docs/guide/contributing.md`](docs/guide/contributing.md), [`scripts/generate_docs.py`](scripts/generate_docs.py), [`.cursor/skills/python-fast-api/SKILL.md`](.cursor/skills/python-fast-api/SKILL.md) |
| Change client–server contract | [`.cursor/skills/client-server/SKILL.md`](.cursor/skills/client-server/SKILL.md) |
| Change Vue UI, layout, or stores | [`.cursor/skills/client-ui/SKILL.md`](.cursor/skills/client-ui/SKILL.md), [`.cursor/skills/vue/SKILL.md`](.cursor/skills/vue/SKILL.md), [`.cursor/skills/pinia/SKILL.md`](.cursor/skills/pinia/SKILL.md) |
| Run stack / preflight / clean one demo tool | [`.cursor/commands/ops.md`](.cursor/commands/ops.md), [`.cursor/commands/maintain.md`](.cursor/commands/maintain.md), [`.cursor/commands/tool-pass.md`](.cursor/commands/tool-pass.md) |
| Run scoped implementation | [`.cursor/commands/task-loop.md`](.cursor/commands/task-loop.md), [`.cursor/agents/README.md`](.cursor/agents/README.md) |

Gortex areas: `analyze(kind:"communities")` or [`.cursor/references/gortex-communities.md`](.cursor/references/gortex-communities.md). `GEMINI.md` and `CLAUDE.md` only point here.
