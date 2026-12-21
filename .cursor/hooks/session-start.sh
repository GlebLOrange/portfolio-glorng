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
    "Branch guardrails: .cursor/skills/agent-workflow/SKILL.md. "
    "Shared context: docs/agent-context.md. "
    "Resume: read only the Active task block of "
    ".cursor/workspace-context/workspace_context.md "
    "(+ <=3 hits: scripts/workspace_context_search.py <keywords>)."
)

env = {"PORTFOLIO_CTX_SESSION": session_id}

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
elif host == "claude":
    print(json.dumps({"additionalContext": context, "env": env}))
else:
    print(json.dumps({"additional_context": context, "env": env}))
PY
