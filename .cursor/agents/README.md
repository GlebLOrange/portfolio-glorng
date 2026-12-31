# Agent Personas & Requirement Bar (`portfolio-glorng`)

Canonical personas (`manager`, `developer`, `qa`, `code-reviewer`) symlink to `~/projects/config/ai-configuration/agents/`; portfolio-only readonly personas live here: `recruiter.md`, `ux.md`.

## Orchestration

`/task-loop` (`.cursor/commands/task-loop.md`): `Manager (Assign TASK) -> Parent creates ai/<slug> -> Developer (Evidence)`. Parent spawns personas in order; personas never spawn personas. `/ops` runs Make targets (no personas).

## Requirement Bar

- Each `requirements` / `acceptance` item is **one testable sentence** inside `scope` (do not restate global rules or `CODING_STANDARDS.md`).
- `anchors`: exact `path:line` or Gortex `symbol_id` so Developer skips cold re-exploration.
- `context`: 1-line relevant note from `docs/agent-context.md` (or `none`).
- `checks`: exact runnable commands (`[]` → `SKIPPED`, never `PASS`).

| Field | Meaning | Verdict |
|---|---|---|
| `requirements` | Constraints on the outcome | `met` \| `unmet` |
| `acceptance` | Observable done-when behavior | `met` \| `unmet` |
| `checks` | Exact commands Developer must run | `PASS` \| `FAIL` \| `SKIPPED` |

## Severity Schemes

- **Code review:** `Critical:` (blocks merge) | *(no prefix)* (required) | `Nit:` | `Optional:` | `FYI`.
- **QA / Recruiter / UX:** `Critical` | `High` | `Medium` | `Low`.
