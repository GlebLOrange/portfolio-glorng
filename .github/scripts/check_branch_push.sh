#!/usr/bin/env bash
# Pre-push guard blocking direct pushes to main and (unless overridden) dev.
#
# Usage:
#   check_branch_push.sh              # Reads git pre-push stdin, or checks current branch
#   check_branch_push.sh --self-check # Runs isolated assertions
#
# Override for dev only: ALLOW_DIRECT_DEV_PUSH=1
set -euo pipefail

check_ref_allowed() {
  local remote_ref="$1"
  local allow_dev="${ALLOW_DIRECT_DEV_PUSH:-0}"
  local branch="${remote_ref#refs/heads/}"

  if [[ "$branch" == "main" ]]; then
    echo "FAIL: direct pushes to 'main' are blocked. Open a PR from 'dev' into 'main'." >&2
    return 1
  fi
  if [[ "$branch" == "dev" && "$allow_dev" != "1" ]]; then
    echo "FAIL: direct pushes to 'dev' are blocked. Branch ai/* off dev and open a PR (or set ALLOW_DIRECT_DEV_PUSH=1)." >&2
    return 1
  fi
  return 0
}

check_stdin_or_head() {
  local status=0
  local saw_line=0
  local local_ref local_oid remote_ref remote_oid

  if [[ ! -t 0 ]]; then
    while read -r local_ref local_oid remote_ref remote_oid; do
      if [[ -z "${local_ref:-}" && -z "${remote_ref:-}" ]]; then
        continue
      fi
      saw_line=1
      if [[ "${local_ref:-}" == "(delete)" ]]; then
        continue
      fi
      if [[ -n "${remote_ref:-}" ]]; then
        if ! check_ref_allowed "$remote_ref"; then
          status=1
        fi
      fi
    done
  fi

  if [[ "$saw_line" -eq 0 ]]; then
    local current_branch
    current_branch="$(git rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
    if [[ -n "$current_branch" && "$current_branch" != "HEAD" ]]; then
      if ! check_ref_allowed "refs/heads/${current_branch}"; then
        status=1
      fi
    fi
  fi

  return "$status"
}

self_check() {
  local script_path
  script_path="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"

  if printf 'refs/heads/main 1111 refs/heads/main 2222\n' | ALLOW_DIRECT_DEV_PUSH=0 bash "$script_path" >/dev/null 2>&1; then
    echo "FAIL: push to main should be blocked" >&2
    exit 1
  fi
  echo "ok: push to main blocked"

  if printf 'refs/heads/main 1111 refs/heads/main 2222\n' | ALLOW_DIRECT_DEV_PUSH=1 bash "$script_path" >/dev/null 2>&1; then
    echo "FAIL: push to main should stay blocked even with ALLOW_DIRECT_DEV_PUSH=1" >&2
    exit 1
  fi
  echo "ok: push to main blocked even with dev override"

  if printf 'refs/heads/dev 1111 refs/heads/dev 2222\n' | ALLOW_DIRECT_DEV_PUSH=0 bash "$script_path" >/dev/null 2>&1; then
    echo "FAIL: push to dev should be blocked by default" >&2
    exit 1
  fi
  echo "ok: push to dev blocked by default"

  if ! printf 'refs/heads/dev 1111 refs/heads/dev 2222\n' | ALLOW_DIRECT_DEV_PUSH=1 bash "$script_path" >/dev/null 2>&1; then
    echo "FAIL: push to dev should be allowed when ALLOW_DIRECT_DEV_PUSH=1" >&2
    exit 1
  fi
  echo "ok: push to dev allowed with ALLOW_DIRECT_DEV_PUSH=1"

  if ! printf 'refs/heads/ai/test 1111 refs/heads/ai/test 0000\n' | bash "$script_path" >/dev/null 2>&1; then
    echo "FAIL: push to ai/* should be allowed" >&2
    exit 1
  fi
  echo "ok: push to ai/* allowed"

  if ! printf '(delete) 0000 refs/heads/ai/old 2222\n' | bash "$script_path" >/dev/null 2>&1; then
    echo "FAIL: branch delete should be allowed" >&2
    exit 1
  fi
  echo "ok: branch delete allowed"

  echo "self-check passed"
}

main() {
  if [[ "${1:-}" == "--self-check" ]]; then
    self_check
    return 0
  fi
  check_stdin_or_head
}

main "$@"
