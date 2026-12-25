#!/usr/bin/env bash
set -euo pipefail

# Session start: constant guardrail context + export session id for later hooks.
# Stdin is the sessionStart payload; pass it as argv because the heredoc replaces stdin.
host="${1:-cursor}"
input="$(cat)"

python3 - <<'PY' "$host" "$input"
import json
import sys

host = sys.argv[1]
raw = sys.argv[2] if len(sys.argv) > 2 else ""
try:
    payload = json.loads(raw) if raw.strip() else {}
except json.JSONDecodeError:
    payload = {}

session_id = str(payload.get("session_id") or "unknown")
context = (
    "Branch guardrails: ~/.cursor/skills/agent-workflow/SKILL.md. "
    "Shared context: docs/agent-context.md. "
    "Local-only execution: never use cloud/remote agents or upload repository contents. "
    "For each implementation task create a fresh ai/<short-kebab> branch and use /task-loop. "
    "Do not commit, push, or perform PR actions unless the user explicitly requests that exact action."
)

env = {"WORKSPACE_CTX_SESSION": session_id}

if host == "antigravity":
    print(
        json.dumps(
            {
                "injectSteps": [
                    {"systemMessage": {"systemMessage": context}},
                ],
                "env": env,
            }
        )
    )
else:
    print(json.dumps({"additional_context": context, "env": env}))
PY
