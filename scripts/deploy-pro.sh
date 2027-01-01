#!/usr/bin/env bash
# Fast-forward the VPS production checkout and rebuild the live portfolio stack.
# Usage: scripts/deploy-pro.sh | scripts/deploy-pro.sh --self-check
set -euo pipefail

PROD_CHECKOUT="/home/deploy/apps/portfolio-glorng"
HEALTH_URL="http://127.0.0.1:8080/api/health"
HEALTH_ATTEMPTS=20
HEALTH_SLEEP_SECS=3

script_path="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/$(basename "${BASH_SOURCE[0]}")"

log() {
  printf '[%s] %s\n' "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" "$*" >&2
}

fail() {
  log "ERROR: $*"
  exit 1
}

assert_prod_checkout() {
  local checkout="$1"
  local expected="$2"
  local resolved expected_resolved

  [[ -d "$checkout" ]] || fail "checkout missing: $checkout"
  [[ -d "$expected" ]] || fail "expected checkout missing: $expected"
  resolved="$(cd "$checkout" && pwd -P)"
  expected_resolved="$(cd "$expected" && pwd -P)"
  [[ "$resolved" == "$expected_resolved" ]] || fail "refusing checkout $resolved (want $expected_resolved)"
  git -C "$resolved" rev-parse --is-inside-work-tree >/dev/null 2>&1 || fail "not a git checkout: $resolved"
}

assert_clean_tree() {
  local checkout="$1"
  local dirty
  dirty="$(git -C "$checkout" status --porcelain)"
  [[ -z "$dirty" ]] || fail "refusing dirty tree in $checkout"
}

assert_on_main() {
  local checkout="$1"
  local branch
  branch="$(git -C "$checkout" rev-parse --abbrev-ref HEAD)"
  [[ "$branch" == "main" ]] || fail "refusing branch $branch (want main)"
}

pull_ff_only() {
  local checkout="$1"
  git -C "$checkout" fetch origin main
  git -C "$checkout" merge --ff-only origin/main
}

rebuild_live_stack() {
  local checkout="$1"
  make -C "$checkout" prod-live
}

wait_for_health() {
  local i
  for ((i = 1; i <= HEALTH_ATTEMPTS; i++)); do
    if curl -sf "$HEALTH_URL" >/dev/null; then
      log "health ok: $HEALTH_URL"
      return 0
    fi
    sleep "$HEALTH_SLEEP_SECS"
  done
  fail "health check failed: $HEALTH_URL"
}

deploy() {
  local checkout="$1"
  local expected="$2"

  assert_prod_checkout "$checkout" "$expected"
  assert_clean_tree "$checkout"
  assert_on_main "$checkout"
  pull_ff_only "$checkout"
  assert_clean_tree "$checkout"
  assert_on_main "$checkout"
  rebuild_live_stack "$checkout"
  wait_for_health
}

expect_fail() {
  local label="$1"
  shift
  if ("$@") >/dev/null 2>&1; then
    fail "self-check: expected failure: $label"
  fi
  log "ok: $label"
}

init_temp_repo() {
  local dir="$1"
  mkdir -p "$dir"
  git -C "$dir" init -q
  git -C "$dir" config user.email "self-check@example.test"
  git -C "$dir" config user.name "self-check"
  printf 'ok\n' >"$dir/README"
  printf '.env\n' >"$dir/.gitignore"
  printf 'placeholder=1\n' >"$dir/.env"
  git -C "$dir" add README .gitignore
  git -C "$dir" commit -q -m "init"
  git -C "$dir" branch -M main
}

self_check() {
  local tmp repo
  tmp="$(mktemp -d "${TMPDIR:-/tmp}/glorng-deploy-pro-self-check.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT

  repo="$tmp/portfolio-glorng"
  init_temp_repo "$repo"

  expect_fail "wrong checkout path" assert_prod_checkout "$repo" "$PROD_CHECKOUT"
  assert_prod_checkout "$repo" "$repo"
  log "ok: matching checkout accepted"

  assert_clean_tree "$repo"
  assert_on_main "$repo"
  log "ok: clean main checkout accepted"

  printf 'dirt\n' >"$repo/dirty.txt"
  expect_fail "dirty tree" assert_clean_tree "$repo"
  rm -f "$repo/dirty.txt"
  [[ -f "$repo/.env" ]] || fail "self-check: .env was removed"
  log "ok: .env left in place"

  git -C "$repo" checkout -q -b feature
  expect_fail "branch is not main" assert_on_main "$repo"
  git -C "$repo" checkout -q main

  git -C "$repo" checkout -q --detach
  expect_fail "detached HEAD" assert_on_main "$repo"
  git -C "$repo" checkout -q main

  if grep -Eq '^[^#]*git[[:space:]]+(reset|stash)' "$script_path"; then
    fail "self-check: deploy script must not reset or stash"
  fi
  if grep -Eq '^[^#]*docker[[:space:]]+volume' "$script_path"; then
    fail "self-check: deploy script must not touch Docker volumes"
  fi
  log "ok: forbidden commands absent"

  # Full deploy must refuse this machine unless it is the VPS production checkout.
  if [[ ! -d "$PROD_CHECKOUT" ]] || [[ "$(pwd -P)" != "$(cd "$PROD_CHECKOUT" && pwd -P)" ]]; then
    expect_fail "live deploy outside production checkout" bash "$script_path"
  fi

  trap - EXIT
  rm -rf "$tmp"
  log "self-check passed"
}

main() {
  case "${1:-}" in
    --self-check)
      self_check
      ;;
    "")
      deploy "$PROD_CHECKOUT" "$PROD_CHECKOUT"
      ;;
    *)
      fail "unknown argument: $1 (use --self-check or no args)"
      ;;
  esac
}

main "$@"
