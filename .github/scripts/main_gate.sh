#!/usr/bin/env bash
# Decide whether main-branch automation should run after a push to main.
#
# Rules:
# - If branch `dev` is missing or not protected: run=true (fallback).
# - If `dev` is protected: run=true only when this SHA came from a merged
#   pull request with base=main and head=dev.
# - If `dev` exists but protection or pulls lookup fails: run=false.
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
  local protected="${2:-}"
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

  if [[ "$protected" != "true" ]]; then
    echo true
    return
  fi

  if [[ -z "$pulls_json" ]]; then
    echo false
    return
  fi

  if echo "$pulls_json" | jq -e '
      type == "array" and
      any(
        (.merged_at != null) and
        (.base.ref == "main") and
        (.head.ref == "dev")
      )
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
  assert_eq "$(decide_from_facts ok false '')" true "dev unprotected -> run"
  assert_eq "$(decide_from_facts error '' '')" false "dev lookup error -> skip"
  assert_eq "$(decide_from_facts ok true '')" false "protected, empty pulls -> skip"
  assert_eq "$(decide_from_facts ok true '[]')" false "protected, no matching PR -> skip"
  assert_eq "$(decide_from_facts ok true '[{"merged_at":"2024-01-01T00:00:00Z","base":{"ref":"main"},"head":{"ref":"dev"}}]')" true "protected + merged dev->main -> run"
  assert_eq "$(decide_from_facts ok true '[{"merged_at":null,"base":{"ref":"main"},"head":{"ref":"dev"}}]')" false "unmerged PR -> skip"
  assert_eq "$(decide_from_facts ok true '[{"merged_at":"2024-01-01T00:00:00Z","base":{"ref":"main"},"head":{"ref":"feature"}}]')" false "wrong head -> skip"
  echo "self-check passed"
}

lookup_dev_branch() {
  local repo="$1"
  local err body

  if ! body="$(gh api "repos/${repo}/branches/dev" 2>"${TMPDIR:-/tmp}/main_gate_dev.err")"; then
    err="$(cat "${TMPDIR:-/tmp}/main_gate_dev.err" 2>/dev/null || true)"
    if echo "$err" | grep -Eqi '404|Not Found'; then
      echo "missing|"
      return 0
    fi
    echo "error looking up repos/${repo}/branches/dev: ${err}" >&2
    echo "error|"
    return 0
  fi

  echo "ok|$(echo "$body" | jq -r '.protected')"
}

lookup_commit_pulls() {
  local repo="$1"
  local sha="$2"
  local err body

  if ! body="$(gh api "repos/${repo}/commits/${sha}/pulls" 2>"${TMPDIR:-/tmp}/main_gate_pulls.err")"; then
    err="$(cat "${TMPDIR:-/tmp}/main_gate_pulls.err" 2>/dev/null || true)"
    echo "error listing pulls for ${sha}: ${err}" >&2
    return 1
  fi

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
    echo "dev exists but is not protected — falling back to run on main" >&2
    emit_run "$(decide_from_facts ok "$protected" '')"
    return 0
  fi

  if ! pulls_json="$(lookup_commit_pulls "$repo" "$sha")"; then
    emit_run false
    return 0
  fi

  emit_run "$(decide_from_facts ok true "$pulls_json")"
}

main "$@"
