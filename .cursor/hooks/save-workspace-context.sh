#!/usr/bin/env bash
set -euo pipefail

# Stop hook: at most one concise micro-save per session, only after agent file edits.
host="${1:-cursor}"
input="$(cat)"

python3 - <<'PY' "$host" "$input"
import json
import os
import re
import sys
from pathlib import Path

host = sys.argv[1]
raw = sys.argv[2] if len(sys.argv) > 2 else ""

def noop() -> None:
    print(json.dumps({"decision": "allow"} if host == "antigravity" else {}))
    raise SystemExit(0)

try:
    payload = json.loads(raw) if raw.strip() else {}
except json.JSONDecodeError:
    noop()

followup = (
    "Micro-save (2-home router): if a durable decision/constraint emerged, append 1 dated line "
    "to docs/agent-context.md (public repo) or memory_save (personal/cross-repo) and state the path. "
    "No new files/rules/skills/git/secrets. Else reply exactly: No workspace context to save."
)

if host == "antigravity":
    if payload.get("terminationReason") != "NO_TOOL_CALL" or bool(payload.get("continuationActive")):
        noop()
    conv = str(payload.get("conversationId") or "unknown")
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", conv)[:120] or "unknown"
    art = payload.get("artifactDirectoryPath")
    base = (Path(art) / "scratch") if art else (Path(os.environ.get("TMPDIR") or "/tmp") / "workspace-ctx")
    path = base / f".workspace-ctx-{safe}.json"
else:
    status = payload.get("status")
    try:
        loop_count = int(payload.get("loop_count", 0))
    except (TypeError, ValueError):
        loop_count = 0
    if status != "completed" or loop_count > 0:
        noop()
    session = os.environ.get("WORKSPACE_CTX_SESSION") or "unknown"
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", session)[:120] or "unknown"
    path = Path(os.environ.get("TMPDIR") or "/tmp") / "workspace-ctx" / f"{safe}.state"

state = {"edited": False, "prompted": False}
if path.is_file():
    try:
        loaded = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(loaded, dict):
            state["edited"] = bool(loaded.get("edited"))
            state["prompted"] = bool(loaded.get("prompted"))
    except (OSError, json.JSONDecodeError):
        pass

if not state["edited"] or state["prompted"]:
    noop()

path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps({"edited": True, "prompted": True}) + "\n", encoding="utf-8")

if host == "antigravity":
    print(json.dumps({"decision": "continue", "reason": followup}))
else:
    print(json.dumps({"followup_message": followup}))
PY
