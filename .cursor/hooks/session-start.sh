#!/usr/bin/env bash
set -euo pipefail

# Session start: static cache-safe context-bus pointer (zero dynamic values).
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

context = (
    "Context bus: docs/agent-context.md. "
    "Local-only; fresh ai/<slug> off dev; /task-loop for implementation; "
    "no unrequested git/checks."
)

if host == "antigravity":
    print(
        json.dumps(
            {
                "injectSteps": [
                    {"systemMessage": {"systemMessage": context}},
                ]
            }
        )
    )
else:
    session_id = str(payload.get("session_id") or "unknown")
    print(
        json.dumps(
            {
                "additional_context": context,
                "env": {"WORKSPACE_CTX_SESSION": session_id},
            }
        )
    )
PY
