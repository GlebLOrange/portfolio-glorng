#!/usr/bin/env bash
# Prevent committing or introducing .env files, private keys, or leaked secrets.
#
# Modes:
#   --staged            Check staged/tracked filenames and scan staged diff for local .env* secret values
#   --ci --base <ref>   Check diff/tracked filenames and scan added lines for high-confidence secret patterns
#   --self-check        Run isolated self-tests in a temporary git repository
set -euo pipefail

usage() {
  echo "Usage: $0 (--staged | --ci --base <ref> | --self-check)" >&2
  exit 2
}

is_forbidden_path() {
  local path="$1"
  if [[ "$path" =~ (^|/)\.env($|\.) ]]; then
    if [[ ! "$path" =~ \.(example|sample|template|dist)$ ]]; then
      echo "env file"
      return 0
    fi
  fi
  if [[ "$path" =~ (\.(pem|key|p12|pfx|jks|session)|(^|/)(id_rsa|id_ed25519|credentials\.json|service-account[^/]*\.json|\.pypirc))$ ]]; then
    echo "sensitive file"
    return 0
  fi
  return 1
}

check_paths_from_stdin() {
  local status=0
  local seen=""
  local path reason
  while IFS= read -r path; do
    if [[ -z "$path" ]]; then
      continue
    fi
    if [[ "$seen" == *$'\n'"$path"$'\n'* ]]; then
      continue
    fi
    seen+=$'\n'"$path"$'\n'
    if reason="$(is_forbidden_path "$path")"; then
      echo "FAIL: forbidden ${reason} tracked/staged/changed: ${path}" >&2
      status=1
    fi
  done
  return "$status"
}

scan_staged_env_values() {
  python3 - <<'PY'
import os
import re
import subprocess
import sys
from pathlib import Path

PLACEHOLDER_RE = re.compile(
    r"(changeme|example|localhost|127\.0\.0\.1|dummy|test|your_|placeholder|http://|https://)",
    re.IGNORECASE,
)
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}
ALLOWED_ENV_SUFFIX_RE = re.compile(r"\.(example|sample|template|dist)$", re.IGNORECASE)
ENV_LINE_RE = re.compile(r"^(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$")

secrets = []  # list of (env_file, key, value)
for root, dirs, files in os.walk("."):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    rel_root = Path(root)
    if len(rel_root.parts) > 3:
        dirs[:] = []
        continue
    for name in files:
        if name != ".env" and not name.startswith(".env."):
            continue
        if ALLOWED_ENV_SUFFIX_RE.search(name):
            continue
        env_path = rel_root / name
        try:
            content = env_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for raw in content.splitlines():
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            m = ENV_LINE_RE.match(line)
            if not m:
                continue
            key, val = m.group(1), m.group(2).strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            elif " #" in val:
                val = val.split(" #", 1)[0].strip()
            if len(val) < 12:
                continue
            if PLACEHOLDER_RE.search(val):
                continue
            secrets.append((str(env_path), key, val))

if not secrets:
    sys.exit(0)

proc = subprocess.run(
    ["git", "diff", "--cached", "-U0", "--no-color"],
    capture_output=True,
    check=True,
)
diff_text = proc.stdout.decode("utf-8", errors="replace")

current_file = ""
found = 0
for line in diff_text.splitlines():
    if line.startswith("+++ b/"):
        current_file = line[6:]
        continue
    if line.startswith("+++ "):
        current_file = ""
        continue
    if not line.startswith("+"):
        continue
    added = line[1:]
    for env_file, key, val in secrets:
        if val in added:
            print(
                f"FAIL: staged diff leaks value of {key} from {env_file} in {current_file}",
                file=sys.stderr,
            )
            found = 1

sys.exit(found)
PY
}

scan_ci_diff() {
  local base_ref="$1"
  python3 - "$base_ref" <<'PY'
import re
import subprocess
import sys

base_ref = sys.argv[1]

ALLOWLIST_RE = re.compile(
    r"(?:(^|/)\.env(?:\.[^/]*)?\.(?:example|template)$"
    r"|\.test\."
    r"|(^|/)tests/"
    r"|\.check\.mjs$"
    r"|(^|/)\.gitleaks\.toml$"
    r"|(^|/)\.github/scripts/check_env_leaks\.sh$)"
)

PLACEHOLDER_RE = re.compile(
    r"(changeme|example|localhost|127\.0\.0\.1|dummy|test|your_|placeholder|http://|https://)",
    re.IGNORECASE,
)

DB_PASS_PLACEHOLDER_RE = re.compile(
    r"(changeme|example|dummy|test|your_|placeholder|password|postgres|user|pass)",
    re.IGNORECASE,
)

PATTERNS = [
    ("github-classic-token", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("github-fine-grained-token", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("openai-style-key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("google-api-key", re.compile(r"AIza[0-9A-Za-z_-]{30,}")),
    ("private-key-header", re.compile(r"BEGIN (?:RSA|EC|OPENSSH|PGP|PRIVATE) PRIVATE KEY")),
]

DB_URL_RE = re.compile(r"DATABASE_URL=postgres(?:ql)?://[^:@\s]+:([^@\s]+)@")
ASSIGN_RE = re.compile(
    r"(?:API_KEY|SECRET_KEY|ACCESS_TOKEN|PRIVATE_KEY|PASSWORD)\s*=\s*['\"]?([A-Za-z0-9/+_=.-]{16,})"
)

proc = subprocess.run(
    ["git", "diff", f"{base_ref}...HEAD", "-U0", "--no-color"],
    capture_output=True,
)
if proc.returncode != 0:
    print(f"FAIL: unable to diff {base_ref}...HEAD", file=sys.stderr)
    err = proc.stderr.decode("utf-8", errors="replace").strip()
    if err:
        print(err, file=sys.stderr)
    sys.exit(2)

diff_text = proc.stdout.decode("utf-8", errors="replace")
current_file = ""
skip_file = False
found = 0

for line in diff_text.splitlines():
    if line.startswith("+++ b/"):
        current_file = line[6:]
        skip_file = bool(ALLOWLIST_RE.search(current_file))
        continue
    if line.startswith("+++ "):
        current_file = ""
        skip_file = True
        continue
    if skip_file or not line.startswith("+"):
        continue
    added = line[1:]

    for rule_name, regex in PATTERNS:
        if regex.search(added):
            print(
                f"FAIL: potential secret ({rule_name}) in {current_file}",
                file=sys.stderr,
            )
            found = 1

    for m in DB_URL_RE.finditer(added):
        pw = m.group(1)
        if not DB_PASS_PLACEHOLDER_RE.search(pw):
            print(
                f"FAIL: potential secret (database-url-password) in {current_file}",
                file=sys.stderr,
            )
            found = 1

    for m in ASSIGN_RE.finditer(added):
        val = m.group(1)
        if not PLACEHOLDER_RE.search(val):
            print(
                f"FAIL: potential secret (hardcoded-assignment) in {current_file}",
                file=sys.stderr,
            )
            found = 1

sys.exit(found)
PY
}

run_staged() {
  local status=0
  local paths
  paths="$({ git diff --cached --name-only --diff-filter=ACMR; git ls-files; })"
  if ! printf '%s\n' "$paths" | check_paths_from_stdin; then
    status=1
  fi
  if ! scan_staged_env_values; then
    status=1
  fi
  if [[ "$status" -eq 0 ]]; then
    echo "ok: check_env_leaks --staged passed"
  fi
  return "$status"
}

run_ci() {
  local base_ref="$1"
  local status=0
  local diff_paths tracked_paths

  if ! diff_paths="$(git diff --name-only --diff-filter=ACMR "${base_ref}...HEAD")"; then
    echo "FAIL: unable to list changed files for ${base_ref}...HEAD" >&2
    return 2
  fi
  tracked_paths="$(git ls-files)"
  if ! printf '%s\n%s\n' "$diff_paths" "$tracked_paths" | check_paths_from_stdin; then
    status=1
  fi
  if ! scan_ci_diff "$base_ref"; then
    status=1
  fi
  if [[ "$status" -eq 0 ]]; then
    echo "ok: check_env_leaks --ci passed"
  fi
  return "$status"
}

self_check() {
  local script_path
  script_path="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"
  _CHECK_ENV_LEAKS_TMP="$(mktemp -d)"
  trap 'rm -rf "${_CHECK_ENV_LEAKS_TMP:-}"' EXIT

  (
    cd "$_CHECK_ENV_LEAKS_TMP"
    git init -q
    git config user.email "selfcheck@example.invalid"
    git config user.name "Self Check"

    # 1. Negative: clean .env.example staged
    printf 'API_KEY=changeme\n' > .env.example
    git add .env.example
    bash "$script_path" --staged >/dev/null
    echo "ok: clean .env.example passes --staged"
    git commit -q -m "chore: seed example"

    # 2. Positive: staged .env blocked
    printf 'SECRET_VAL=supersecretvalue999\n' > .env
    git add -f .env
    if bash "$script_path" --staged >/dev/null 2>&1; then
      echo "FAIL: tracked .env should fail --staged" >&2
      exit 1
    fi
    git rm -q --cached .env
    echo "ok: staged .env blocked"

    # 3. Positive: staged .pem blocked
    printf 'not a real key\n' > server.pem
    git add -f server.pem
    if bash "$script_path" --staged >/dev/null 2>&1; then
      echo "FAIL: .pem should fail --staged" >&2
      exit 1
    fi
    git rm -q --cached server.pem
    rm -f server.pem
    echo "ok: staged .pem blocked"

    # 4. Positive: value from local untracked .env leaked into staged file (never printed)
    local fake_val="Zx9QvM3kL8pR2wT5"
    printf 'MY_TOKEN=%s\n' "$fake_val" > .env
    printf 'token = "%s"\n' "$fake_val" > app.txt
    git add app.txt
    local leak_out=""
    if leak_out="$(bash "$script_path" --staged 2>&1)"; then
      echo "FAIL: leaked local .env value should fail --staged" >&2
      exit 1
    fi
    if [[ "$leak_out" == *"$fake_val"* ]]; then
      echo "FAIL: output must never print leaked secret value" >&2
      exit 1
    fi
    git rm -q --cached app.txt
    rm -f .env app.txt
    echo "ok: leaked .env value blocked without printing value"

    # 5. Negative: CI clean diff + allowlisted paths pass
    git branch -M main
    local fake_gh_tok
    fake_gh_tok="$(python3 -c 'print("ghp_" + "A" * 24)')"
    mkdir -p tests
    printf 'fixture=%s\n' "$fake_gh_tok" > tests/fixture.txt
    printf 'fixture=%s\n' "$fake_gh_tok" > sample.test.js
    printf 'API_KEY=changeme\n' >> .env.example
    git add tests/fixture.txt sample.test.js .env.example
    git commit -q -m "chore: allowlisted fixtures"
    bash "$script_path" --ci --base HEAD~1 >/dev/null
    echo "ok: allowlisted CI paths pass"

    # 6. Positive: CI diff adding token in non-allowlisted file fails without printing token
    printf 'TOKEN=%s\n' "$fake_gh_tok" > leak.txt
    git add leak.txt
    git commit -q -m "chore: add leak"
    local ci_out=""
    if ci_out="$(bash "$script_path" --ci --base HEAD~1 2>&1)"; then
      echo "FAIL: CI token leak should fail --ci" >&2
      exit 1
    fi
    if [[ "$ci_out" == *"$fake_gh_tok"* ]]; then
      echo "FAIL: CI output must never print secret value" >&2
      exit 1
    fi
    echo "ok: CI secret pattern blocked without printing value"
  )

  echo "self-check passed"
}

main() {
  if [[ $# -eq 0 ]]; then
    usage
  fi
  case "$1" in
    --staged)
      run_staged
      ;;
    --ci)
      if [[ "${2:-}" != "--base" || -z "${3:-}" ]]; then
        usage
      fi
      run_ci "$3"
      ;;
    --self-check)
      self_check
      ;;
    *)
      usage
      ;;
  esac
}

main "$@"
