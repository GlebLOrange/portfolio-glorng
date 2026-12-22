#!/usr/bin/env bash
# Decide whether main-branch automation should run after a push to main.
#
# Rules:
# - If branch `dev` is missing (404): run=true (fallback).
# - If branch `dev` exists (even if protected == false, e.g. private Free-plan repos):
#   run=true only when this SHA came from a merged pull request with base=main and head=dev.
# - If `dev` lookup or pulls lookup fails: run=false.
set -euo pipefail

emit_run() {
  local value="$1"
  if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    echo "run=${value}" >>"$GITHUB_OUTPUT"
  fi
  echo "run=${value}"
}

# decide_from_facts <dev_status> <protected|empty> <pulls_json|empty>
# dev_status: missing | ok | error
decide_from_facts() {
  local dev_status="$1"
  local _protected="${2:-}"
  local pulls_json="${3:-}"

  case "$dev_status" in
    missing)
      echo true
      return
      ;;
    error)
      echo false
      return
      ;;
    ok) ;;
    *)
      echo false
      return
      ;;
  esac

  if [[ -z "$pulls_json" ]]; then
    echo false
    return
  fi

  if printf '%s' "$pulls_json" | python3 -c '
import json, sys
try:
    data = json.load(sys.stdin)
except Exception:
    sys.exit(1)
if not isinstance(data, list):
    sys.exit(1)
matched = any(
    isinstance(pr, dict)
    and pr.get("merged_at") is not None
    and (pr.get("base") or {}).get("ref") == "main"
    and (pr.get("head") or {}).get("ref") == "dev"
    for pr in data
)
sys.exit(0 if matched else 1)
' >/dev/null 2>&1; then
    echo true
  else
    echo false
  fi
}

self_check() {
  assert_eq() {
    local got="$1" want="$2" label="$3"
    if [[ "$got" != "$want" ]]; then
      echo "FAIL: $label (got=$got want=$want)" >&2
      exit 1
    fi
    echo "ok: $label"
  }

  assert_eq "$(decide_from_facts missing '' '')" true "dev missing -> run"
  assert_eq "$(decide_from_facts error '' '')" false "dev lookup error -> skip"

  # Unprotected dev (e.g. private Free-plan repos) still enforces merged dev->main PR
  assert_eq "$(decide_from_facts ok false '')" false "unprotected dev, empty pulls -> skip"
  assert_eq "$(decide_from_facts ok false '[]')" false "unprotected dev, no matching PR -> skip"
  assert_eq "$(decide_from_facts ok false '[{"merged_at":"2024-01-01T00:00:00Z","base":{"ref":"main"},"head":{"ref":"dev"}}]')" true "unprotected dev + merged dev->main -> run"
  assert_eq "$(decide_from_facts ok false '[{"merged_at":null,"base":{"ref":"main"},"head":{"ref":"dev"}}]')" false "unprotected dev + unmerged PR -> skip"
  assert_eq "$(decide_from_facts ok false '[{"merged_at":"2024-01-01T00:00:00Z","base":{"ref":"main"},"head":{"ref":"feature"}}]')" false "unprotected dev + wrong head -> skip"

  # Protected dev enforces merged dev->main PR
  assert_eq "$(decide_from_facts ok true '')" false "protected dev, empty pulls -> skip"
  assert_eq "$(decide_from_facts ok true '[]')" false "protected dev, no matching PR -> skip"
  assert_eq "$(decide_from_facts ok true '[{"merged_at":"2024-01-01T00:00:00Z","base":{"ref":"main"},"head":{"ref":"dev"}}]')" true "protected dev + merged dev->main -> run"
  assert_eq "$(decide_from_facts ok true '[{"merged_at":null,"base":{"ref":"main"},"head":{"ref":"dev"}}]')" false "protected dev + unmerged PR -> skip"
  assert_eq "$(decide_from_facts ok true '[{"merged_at":"2024-01-01T00:00:00Z","base":{"ref":"main"},"head":{"ref":"feature"}}]')" false "protected dev + wrong head -> skip"

  echo "self-check passed"
}

lookup_dev_branch() {
  local repo="$1"
  local errfile err body protected
  errfile="$(mktemp)"

  if ! body="$(gh api "repos/${repo}/branches/dev" 2>"$errfile")"; then
    err="$(cat "$errfile" 2>/dev/null || true)"
    rm -f "$errfile"
    if printf '%s' "$err" | grep -Eqi '404|Not Found'; then
      echo "missing|"
      return 0
    fi
    echo "error looking up repos/${repo}/branches/dev: ${err}" >&2
    echo "error|"
    return 0
  fi
  rm -f "$errfile"

  protected="$(printf '%s' "$body" | python3 -c 'import json,sys; print(str(json.load(sys.stdin).get("protected", False)).lower())' 2>/dev/null || echo false)"
  echo "ok|${protected}"
}

lookup_commit_pulls() {
  local repo="$1"
  local sha="$2"
  local errfile err body
  errfile="$(mktemp)"

  if ! body="$(gh api "repos/${repo}/commits/${sha}/pulls" 2>"$errfile")"; then
    err="$(cat "$errfile" 2>/dev/null || true)"
    rm -f "$errfile"
    echo "error listing pulls for ${sha}: ${err}" >&2
    return 1
  fi
  rm -f "$errfile"

  echo "$body"
}

main() {
  if [[ "${1:-}" == "--self-check" ]]; then
    self_check
    return 0
  fi

  local repo="${GITHUB_REPOSITORY:?GITHUB_REPOSITORY is required}"
  local sha="${GITHUB_SHA:?GITHUB_SHA is required}"
  local status_line status protected pulls_json

  status_line="$(lookup_dev_branch "$repo")"
  status="${status_line%%|*}"
  protected="${status_line#*|}"

  if [[ "$status" == "missing" ]]; then
    echo "dev branch missing — falling back to run on main" >&2
    emit_run "$(decide_from_facts missing '' '')"
    return 0
  fi

  if [[ "$status" == "error" ]]; then
    emit_run false
    return 0
  fi

  if [[ "$protected" != "true" ]]; then
    echo "dev exists (unprotected) — still requiring merged dev->main PR" >&2
  fi

  if ! pulls_json="$(lookup_commit_pulls "$repo" "$sha")"; then
    emit_run false
    return 0
  fi

  emit_run "$(decide_from_facts ok "$protected" "$pulls_json")"
}

main "$@"
