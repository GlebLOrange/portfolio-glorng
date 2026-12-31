# Task loop (Manager -> Developer)

Strict local implementation orchestrator. Stay in this local checkout; no commits, pushes, or PR actions unless explicitly requested.

```text
$ARGUMENTS
```

If empty, ask once for the task text and stop.

## 1 — Manager (Assign)

Spawn `manager` with **only**:

```text
Mode: Assign (task-loop).
User request:
<paste $ARGUMENTS>

Check docs/agent-context.md if relevant and use Gortex.
Emit ONLY one TASK YAML with `context:` and `anchors:` passing .cursor/agents/README.md, then stop.
```

Wait for `TASK` YAML. If recommendations instead, ask once for Assign-mode YAML only; else stop and show what Manager returned.

## 2 — Branch (Parent)

Create a fresh `ai/<slug>` branch off `dev` (or default branch if no `dev`) using `branch_hint`. Stop if that branch already exists.

## 3 — Developer

Spawn `developer` with **only** the `TASK` YAML (never forward parent chat history) plus:

```text
Implement this TASK on the fresh `ai/<slug>` branch created by parent.
Start from `TASK.anchors` + `TASK.context`; stay strictly in `TASK.scope`; run ONLY `TASK.checks`.
Return ONLY the compact Developer evidence block.
```

## Final message

```text
## Task-loop result
- Branch: …
- TASK: …
- Requirement bar: …
- Changed: …
- Checks: …
- Context: …
- Next: review / commit / PR when ready
```
