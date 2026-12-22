#!/usr/bin/env bash
# Validate Conventional Commit subject line (commit-msg hook).
#
# Usage:
#   check_commit_msg.sh <commit-msg-file>
#   check_commit_msg.sh --self-check
set -euo pipefail

SUBJECT_RE='^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\([a-z0-9._/-]+\))?(!)?: .+'
MERGE_RE='^Merge '
REVERT_RE='^Revert "'

validate_subject() {
  local subject="$1"
  if [[ -z "$subject" ]]; then
    return 1
  fi
  if [[ "$subject" =~ $SUBJECT_RE ]]; then
    return 0
  fi
  if [[ "$subject" =~ $MERGE_RE ]]; then
    return 0
  fi
  if [[ "$subject" =~ $REVERT_RE ]]; then
    return 0
  fi
  return 1
}

read_subject() {
  local msg_file="$1"
  local line
  while IFS= read -r line || [[ -n "$line" ]]; do
    line="${line%$'\r'}"
    if [[ -z "$line" || "$line" == \#* ]]; then
      continue
    fi
    printf '%s' "$line"
    return 0
  done <"$msg_file"
  return 0
}

self_check() {
  assert_ok() {
    local msg="$1"
    if ! validate_subject "$msg"; then
      echo "FAIL: expected valid subject: ${msg}" >&2
      exit 1
    fi
    echo "ok: valid '${msg}'"
  }
  assert_fail() {
    local msg="$1"
    if validate_subject "$msg"; then
      echo "FAIL: expected invalid subject: ${msg}" >&2
      exit 1
    fi
    echo "ok: rejected '${msg}'"
  }

  assert_ok "feat: add unified CI governance"
  assert_ok "fix(api/v1): handle empty response"
  assert_ok "chore(ci)!: drop legacy workflow"
  assert_ok "docs: update README"
  assert_ok "Merge pull request #42 from GlebLOrange/dev"
  assert_ok 'Revert "feat: add widget"'

  assert_fail ""
  assert_fail "update stuff"
  assert_fail "feat:missing space"
  assert_fail "Feature: capitalized type"
  assert_fail "fix(UPPER): uppercase scope"

  echo "self-check passed"
}

main() {
  if [[ $# -eq 0 ]]; then
    echo "Usage: $0 (<commit-msg-file> | --self-check)" >&2
    exit 2
  fi
  if [[ "$1" == "--self-check" ]]; then
    self_check
    return 0
  fi
  local msg_file="$1"
  if [[ ! -f "$msg_file" ]]; then
    echo "FAIL: commit message file not found: ${msg_file}" >&2
    exit 2
  fi
  local subject
  subject="$(read_subject "$msg_file")"
  if ! validate_subject "$subject"; then
    cat >&2 <<EOF
FAIL: invalid commit message subject: "${subject}"
Expected Conventional Commit format:
  <type>(<optional-scope>)<!>: <description>
Types: feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert
(Merge commits and 'Revert "..."' are also allowed.)
EOF
    exit 1
  fi
}

main "$@"
