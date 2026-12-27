#!/usr/bin/env bash
# Host restore drill: fetch or use local dumps, restore Mongo into glorng-drill,
# extract media into a spare directory. Never writes live MEDIA_DIR or default
# Compose project volumes.
# Usage: scripts/restore_drill.sh [--self-check]
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

DRILL_PROJECT="glorng-drill"
DRILL_COMPOSE_FILE="docker-compose.prod.yml"

log() {
  printf '[%s] %s\n' "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" "$*" >&2
}

fail() {
  log "ERROR: $*"
  exit 1
}

source_dotenv() {
  if [[ -f .env ]]; then
    set -a
    # shellcheck disable=SC1091
    source .env
    set +a
  fi
}

apply_restore_defaults() {
  BACKUP_DIR="${BACKUP_DIR:-./backups}"
  RESTORE_DRILL_FETCH_DIR="${RESTORE_DRILL_FETCH_DIR:-/tmp/glorng-restore-drill-fetch}"
  RESTORE_DRILL_MEDIA_DIR="${RESTORE_DRILL_MEDIA_DIR:-/tmp/glorng-media-drill}"
  DRILL_BACKEND_SUBNET="${RESTORE_DRILL_BACKEND_SUBNET:-172.29.0.0/24}"
}

realpath_of() {
  local path="$1"
  local dir suffix

  if [[ "$path" != /* ]]; then
    path="$PWD/$path"
  fi

  if [[ -d "$path" ]]; then
    (cd "$path" && pwd -P)
    return 0
  fi
  if [[ -e "$path" ]]; then
    dir="$(dirname "$path")"
    printf '%s/%s\n' "$(cd "$dir" && pwd -P)" "$(basename "$path")"
    return 0
  fi

  # Resolve existing parents so a missing spare dir can be rejected before mkdir.
  dir="$path"
  suffix=""
  while [[ ! -d "$dir" && "$dir" != "/" ]]; do
    suffix="/$(basename "$dir")$suffix"
    dir="$(dirname "$dir")"
  done
  if [[ -d "$dir" ]]; then
    printf '%s%s\n' "$(cd "$dir" && pwd -P)" "$suffix"
    return 0
  fi
  printf '%s\n' "$path"
}

assert_drill_isolation() {
  if [[ ! -f "$DRILL_COMPOSE_FILE" ]]; then
    fail "compose file missing: $DRILL_COMPOSE_FILE"
  fi
}

compose() {
  assert_drill_isolation
  DOCKER_BACKEND_SUBNET="${DRILL_BACKEND_SUBNET:-172.29.0.0/24}" \
    docker compose -f "$DRILL_COMPOSE_FILE" -p "$DRILL_PROJECT" "$@"
}

require_nonempty() {
  local path="$1"
  local label="$2"
  if [[ ! -f "$path" ]]; then
    fail "${label} is missing: $path"
  fi
  if [[ ! -s "$path" ]]; then
    fail "${label} is empty: $path"
  fi
}

verify_gzip() {
  local path="$1"
  local label="$2"
  gzip -t "$path" || fail "${label} failed gzip -t: $path"
}

assert_spare_media_dir() {
  local spare="$1"
  local spare_real live_real candidate

  spare_real="$(realpath_of "$spare")"

  for candidate in \
    "${MEDIA_DIR:-}" \
    "$root/server/media" \
    "$root/media" \
    "$root/server_media"; do
    [[ -n "$candidate" ]] || continue
    live_real="$(realpath_of "$candidate")"
    case "$spare_real" in
      "$live_real"|"$live_real"/*)
        fail "media extract dir must not be live MEDIA_DIR or host media path: $spare_real"
        ;;
    esac
  done

  mkdir -p "$spare"
}

run_offsite_fetch() {
  local fetch_cmd="${RESTORE_DRILL_FETCH_CMD:-}"
  local fetch_dir="${RESTORE_DRILL_FETCH_DIR:-}"

  if [[ -z "$fetch_cmd" ]]; then
    return 0
  fi

  mkdir -p "$fetch_dir"
  log "Running offsite fetch: $fetch_cmd"
  bash -c "$fetch_cmd" || fail "offsite fetch failed"
}

resolve_archive_path() {
  local kind="$1"
  local override nested flat label candidate

  case "$kind" in
    mongo)
      override="${RESTORE_DRILL_MONGO_PATH:-}"
      nested="mongodb/proj_portfolio_mongo_latest.archive.gz"
      flat="proj_portfolio_mongo_latest.archive.gz"
      label="Mongo archive"
      ;;
    media)
      override="${RESTORE_DRILL_MEDIA_PATH:-}"
      nested="media/proj_portfolio_media_latest.tar.gz"
      flat="proj_portfolio_media_latest.tar.gz"
      label="Media archive"
      ;;
    *)
      fail "unknown archive kind: $kind"
      ;;
  esac

  if [[ -n "$override" ]]; then
    printf '%s\n' "$override"
    return 0
  fi

  if [[ -n "${RESTORE_DRILL_FETCH_CMD:-}" ]]; then
    for candidate in \
      "${RESTORE_DRILL_FETCH_DIR}/$nested" \
      "${RESTORE_DRILL_FETCH_DIR}/$flat"; do
      if [[ -f "$candidate" ]]; then
        printf '%s\n' "$candidate"
        return 0
      fi
    done
    fail "${label} missing after offsite fetch under ${RESTORE_DRILL_FETCH_DIR}"
  fi

  printf '%s\n' "${BACKUP_DIR}/$nested"
}

wait_for_drill_mongo() {
  local attempt
  for attempt in $(seq 1 30); do
    if compose exec -T mongodb mongosh \
      --username "$MONGODB_USER" \
      --password "$MONGODB_PASSWORD" \
      --authenticationDatabase admin \
      --quiet \
      --eval "db.adminCommand('ping').ok" >/dev/null 2>&1; then
      return 0
    fi
    sleep 2
  done
  fail "glorng-drill mongodb did not become ready"
}

assert_running_drill_project() {
  local cid project
  cid="$(compose ps -q mongodb)"
  [[ -n "$cid" ]] || fail "glorng-drill mongodb container is not running"
  project="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$cid")"
  if [[ "$project" != "$DRILL_PROJECT" ]]; then
    fail "running Mongo is not isolated in ${DRILL_PROJECT} (got: ${project:-empty})"
  fi
}

restore_mongo() {
  local dump_path="$1"
  local db_name="${MONGODB_DB:-db_mongodb}"
  log "Restoring Mongo (${db_name}.*) into ${DRILL_PROJECT} from $dump_path"
  # --drop is scoped to the throwaway glorng-drill project only.
  # --nsInclude skips admin.system.users so MongoDB 8 auth stays valid during createIndexes.
  gunzip -c "$dump_path" | compose exec -T mongodb mongorestore \
    --username "$MONGODB_USER" \
    --password "$MONGODB_PASSWORD" \
    --authenticationDatabase admin \
    --nsInclude="${db_name}.*" \
    --archive \
    --drop
}

extract_media() {
  local archive_path="$1"
  local spare_dir="$2"
  log "Extracting media archive into spare dir $spare_dir"
  tar xzf "$archive_path" -C "$spare_dir"
}

expect_fail() {
  local label="$1"
  shift
  if ("$@") >/dev/null 2>&1; then
    fail "self-check: expected failure: $label"
  fi
}

self_check() {
  local tmp missing empty bad good spare_ok live_child

  [[ -f "$root/$DRILL_COMPOSE_FILE" ]] || fail "self-check: $DRILL_COMPOSE_FILE missing"
  assert_drill_isolation

  tmp="$(mktemp -d "${TMPDIR:-/tmp}/glorng-restore-drill-self-check.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT

  missing="$tmp/missing.archive.gz"
  empty="$tmp/empty.archive.gz"
  bad="$tmp/bad.archive.gz"
  good="$tmp/good.archive.gz"
  : >"$empty"
  printf 'not-gzip\n' >"$bad"
  printf 'ok\n' | gzip -c >"$good"

  expect_fail "missing archive" require_nonempty "$missing" "Mongo archive"
  expect_fail "empty archive" require_nonempty "$empty" "Mongo archive"
  expect_fail "bad gzip" verify_gzip "$bad" "Mongo archive"
  require_nonempty "$good" "Mongo archive"
  verify_gzip "$good" "Mongo archive"

  live_child="$root/server/media/glorng-restore-drill-self-check"
  expect_fail "live host media path" assert_spare_media_dir "$root/server/media"
  expect_fail "path under live host media" assert_spare_media_dir "$live_child"
  if [[ -e "$live_child" ]]; then
    fail "self-check: spare-dir guard created a path under live host media"
  fi

  spare_ok="$tmp/media-spare"
  assert_spare_media_dir "$spare_ok"
  [[ -d "$spare_ok" ]] || fail "self-check: spare media dir was not created"

  trap - EXIT
  rm -rf "$tmp"
  log "self-check ok"
}

run_drill() {
  source_dotenv
  apply_restore_defaults
  assert_drill_isolation
  run_offsite_fetch

  local mongo_path media_path
  mongo_path="$(resolve_archive_path mongo)"
  media_path="$(resolve_archive_path media)"

  require_nonempty "$mongo_path" "Mongo archive"
  verify_gzip "$mongo_path" "Mongo archive"
  require_nonempty "$media_path" "Media archive"
  verify_gzip "$media_path" "Media archive"

  : "${MONGODB_USER:?MONGODB_USER is required}"
  : "${MONGODB_PASSWORD:?MONGODB_PASSWORD is required}"

  assert_spare_media_dir "$RESTORE_DRILL_MEDIA_DIR"

  log "Starting throwaway Mongo (project ${DRILL_PROJECT})"
  compose up -d mongodb
  wait_for_drill_mongo
  assert_running_drill_project
  restore_mongo "$mongo_path"
  extract_media "$media_path" "$RESTORE_DRILL_MEDIA_DIR"

  log "Restore drill completed. Spot-check glorng-drill Mongo and $RESTORE_DRILL_MEDIA_DIR"
  log "Tear down: DOCKER_BACKEND_SUBNET=${DRILL_BACKEND_SUBNET:-172.29.0.0/24} docker compose -f docker-compose.prod.yml -p glorng-drill down -v"
}

main() {
  case "${1:-}" in
    --self-check)
      self_check
      ;;
    "")
      run_drill
      ;;
    *)
      fail "unknown argument: $1 (use --self-check or no args)"
      ;;
  esac
}

main "$@"
