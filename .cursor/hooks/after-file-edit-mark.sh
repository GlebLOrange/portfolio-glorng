#!/usr/bin/env bash
set -euo pipefail

# Mark session as having agent file edits (Cursor afterFileEdit / Antigravity PostToolUse).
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
try:
    payload = json.loads(raw) if raw.strip() else {}
except json.JSONDecodeError:
    payload = {}

if host == "antigravity":
    conv = str(payload.get("conversationId") or "unknown")
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", conv)[:120] or "unknown"
    art = payload.get("artifactDirectoryPath")
    base = (Path(art) / "scratch") if art else (Path(os.environ.get("TMPDIR") or "/tmp") / "workspace-ctx")
    path = base / f".workspace-ctx-{safe}.json"
else:
    session = os.environ.get("WORKSPACE_CTX_SESSION") or "unknown"
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", session)[:120] or "unknown"
    path = Path(os.environ.get("TMPDIR") or "/tmp") / "workspace-ctx" / f"{safe}.state"

path.parent.mkdir(parents=True, exist_ok=True)
state = {"edited": True, "prompted": False}
if path.is_file():
    try:
        prev = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(prev, dict) and prev.get("prompted"):
            state["prompted"] = True
    except (OSError, json.JSONDecodeError):
        pass

path.write_text(json.dumps(state) + "\n", encoding="utf-8")
print("{}")
PY
