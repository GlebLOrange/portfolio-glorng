#!/usr/bin/env bash
# Daily DB maintenance: backup MongoDB/Redis/media,
# verify, rotate, optional offsite, notify.
# Migration runs separately via --migrate.
# Usage: scripts/db_maintenance.sh [-f <compose-file>]... [--check-stale|--migrate]
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"

BACKUP_LOG_PATH="${BACKUP_CRON_LOG:-$root/logs/backup.log}"
BACKUP_LOG_MAX_BYTES="${BACKUP_LOG_MAX_BYTES:-5242880}"
CLI_COMPOSE_FILES=()

log() {
  printf '[%s] %s\n' "$(date -u +"%Y-%m-%dT%H:%M:%SZ")" "$*" >&2
}

fail() {
  log "ERROR: $*"
  exit 1
}

require_nonempty() {
  local path="$1"
  local label="$2"
  if [[ ! -s "$path" ]]; then
    fail "${label} is empty: $path"
  fi
}

verify_gzip() {
  local path="$1"
  local label="$2"
  gzip -t "$path" || fail "${label} failed gzip -t: $path"
}

source_dotenv() {
  if [[ -f .env ]]; then
    set -a
    # shellcheck disable=SC1091
    source .env
    set +a
  fi
}

apply_backup_defaults() {
  BACKUP_DIR="${BACKUP_DIR:-./backups}"
  BACKUP_COMPOSE_FILE="${BACKUP_COMPOSE_FILE:-docker-compose.prod.yml}"
  BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"
  BACKUP_RETENTION_WEEKS="${BACKUP_RETENTION_WEEKS:-4}"
  BACKUP_NOTIFY="${BACKUP_NOTIFY:-true}"
  BACKUP_OFFSITE_CMD="${BACKUP_OFFSITE_CMD:-}"
  BACKUP_REQUIRE_OFFSITE="${BACKUP_REQUIRE_OFFSITE:-false}"
  BACKUP_STALE_HOURS="${BACKUP_STALE_HOURS:-26}"
  LOCK_DIR="${BACKUP_DIR}/.db_maintenance.lock.d"
  LAST_SUCCESS_PATH="${BACKUP_DIR}/LAST_SUCCESS"
}

load_env() {
  source_dotenv

  : "${MONGODB_USER:?MONGODB_USER is required}"
  : "${MONGODB_PASSWORD:?MONGODB_PASSWORD is required}"
  : "${REDIS_PASSWORD:?REDIS_PASSWORD is required}"

  apply_backup_defaults
}

# Stale check only needs notify knobs + BACKUP_DIR (no DB passwords).
load_env_notify() {
  source_dotenv
  apply_backup_defaults
}

compose() {
  local -a compose_args=()
  local -a files=()
  local f
  if (( ${#CLI_COMPOSE_FILES[@]} > 0 )); then
    files=("${CLI_COMPOSE_FILES[@]}")
  else
    read -r -a files <<<"${BACKUP_COMPOSE_FILE:-docker-compose.prod.yml}"
  fi
  for f in "${files[@]}"; do
    compose_args+=(-f "$f")
  done
  docker compose "${compose_args[@]}" "$@"
}

redis_cli() {
  REDISCLI_AUTH="$REDIS_PASSWORD" compose exec -T -e REDISCLI_AUTH redis redis-cli "$@"
}

ensure_stack_ready() {
  compose up -d mongodb redis
  compose exec -T mongodb sh -c \
    'mongosh --username "$MONGO_INITDB_ROOT_USERNAME" --password "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --quiet --eval "db.adminCommand(\"ping\").ok"' \
    >/dev/null
}

run_migrate() {
  log "Running migrate service (Mongo indexes)"
  compose run --rm migrate
}

backup_mongodb() {
  local stamp="$1"
  local out_dir="$BACKUP_DIR/mongodb"
  local dump_path="$out_dir/proj_portfolio_mongo_${stamp}.archive.gz"
  mkdir -p "$out_dir"

  log "Backing up MongoDB to $dump_path"
  # Full instance archive (all DBs) for disaster recovery of the primary store.
  compose exec -T mongodb sh -c \
    'exec mongodump --username "$MONGO_INITDB_ROOT_USERNAME" --password "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --archive' \
    | gzip >"$dump_path"

  require_nonempty "$dump_path" "MongoDB dump"
  verify_gzip "$dump_path" "MongoDB dump"

  ln -sf "$(basename "$dump_path")" "$out_dir/proj_portfolio_mongo_latest.archive.gz"
  echo "$dump_path"
}

backup_redis() {
  local stamp="$1"
  local out_dir="$BACKUP_DIR/redis"
  local out_path="$out_dir/proj_portfolio_redis_${stamp}.rdb"
  local lastsave_before lastsave_now in_progress
  local waited=0
  local max_wait="${REDIS_BGSAVE_TIMEOUT_SECONDS:-120}"
  mkdir -p "$out_dir"

  log "Backing up Redis to $out_path"
  lastsave_before="$(redis_cli LASTSAVE | tr -d '[:space:]')"
  redis_cli BGSAVE >/dev/null
  while (( waited < max_wait )); do
    sleep 1
    waited=$(( waited + 1 ))
    lastsave_now="$(redis_cli LASTSAVE | tr -d '[:space:]')"
    in_progress="$(redis_cli INFO persistence | tr -d '\r' | awk -F: '/^rdb_bgsave_in_progress:/{print $2}')"
    if [[ "$lastsave_now" != "$lastsave_before" || "$in_progress" == "0" ]]; then
      break
    fi
  done
  if (( waited >= max_wait )); then
    fail "Redis BGSAVE did not complete within ${max_wait}s"
  fi
  compose cp "redis:/data/dump.rdb" "$out_path"
  require_nonempty "$out_path" "Redis dump"
  ln -sf "$(basename "$out_path")" "$out_dir/proj_portfolio_redis_latest.rdb"
}

resolve_media_volume() {
  local cid project_name vol_name
  cid="$(compose ps -q mongodb | head -n 1)"
  if [[ -n "$cid" ]]; then
    project_name="$(docker inspect --format '{{index .Config.Labels "com.docker.compose.project"}}' "$cid" 2>/dev/null || true)"
  fi
  if [[ -z "${project_name:-}" ]]; then
    project_name="$(basename "$root")"
  fi
  vol_name="$(docker volume ls -q \
    --filter "label=com.docker.compose.project=${project_name}" \
    --filter "label=com.docker.compose.volume=server_media" \
    | head -n 1)"
  printf '%s\n' "${vol_name:-${project_name}_server_media}"
}

backup_media() {
  local stamp="$1"
  local out_dir="$BACKUP_DIR/media"
  local out_dir_abs media_vol
  local out_path="$out_dir/proj_portfolio_media_${stamp}.tar.gz"
  mkdir -p "$out_dir"
  out_dir_abs="$(cd "$out_dir" && pwd -P)"
  media_vol="$(resolve_media_volume)"

  log "Backing up media volume (${media_vol}) to $out_path"
  docker run --rm \
    -v "${media_vol}:/data:ro" \
    -v "${out_dir_abs}:/out" \
    alpine:3.21 \
    sh -c "tar czf /out/proj_portfolio_media_${stamp}.tar.gz -C /data ."
  require_nonempty "$out_path" "Media archive"
  verify_gzip "$out_path" "Media archive"
  ln -sf "$(basename "$out_path")" "$out_dir/proj_portfolio_media_latest.tar.gz"
}

is_weekly_keeper() {
  local file_path="$1"
  local keep_weeks="$2"
  local file_date day_of_week cutoff_ts file_ts

  file_date="$(basename "$file_path" | sed -n 's/.*_\([0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}\)_.*/\1/p')"
  if [[ -z "$file_date" ]]; then
    return 1
  fi

  day_of_week="$(date -j -f "%Y-%m-%d" "$file_date" "+%u" 2>/dev/null || date -d "$file_date" "+%u")"
  if [[ "$day_of_week" != "7" ]]; then
    return 1
  fi

  file_ts="$(date -j -f "%Y-%m-%d" "$file_date" "+%s" 2>/dev/null || date -d "$file_date" "+%s")"
  cutoff_ts="$(date -v-"${keep_weeks}"w "+%s" 2>/dev/null || date -d "${keep_weeks} weeks ago" "+%s")"
  [[ "$file_ts" -ge "$cutoff_ts" ]]
}

rotate_dated_backups() {
  local dir="$1"
  local glob_pattern="$2"
  local latest_name="$3"
  local keep_days="$BACKUP_RETENTION_DAYS"
  local keep_weeks="$BACKUP_RETENTION_WEEKS"
  local file age_days

  shopt -s nullglob
  for file in "$dir"/$glob_pattern; do
    [[ "$(basename "$file")" == "$latest_name" ]] && continue
    age_days=$(( ( $(date +%s) - $(stat -f %m "$file" 2>/dev/null || stat -c %Y "$file") ) / 86400 ))
    if (( age_days <= keep_days )); then
      continue
    fi
    if is_weekly_keeper "$file" "$keep_weeks"; then
      continue
    fi
    log "Removing old backup: $file"
    rm -f "$file"
  done
  shopt -u nullglob
}

rotate_backups() {
  log "Rotating backups (keep ${BACKUP_RETENTION_DAYS} days, ${BACKUP_RETENTION_WEEKS} weekly Sunday copies)"
  rotate_dated_backups "$BACKUP_DIR/mongodb" "proj_portfolio_mongo_*.archive.gz" "proj_portfolio_mongo_latest.archive.gz"

  # Media is durable user content — same daily + Sunday policy as Mongo.
  rotate_dated_backups "$BACKUP_DIR/media" "proj_portfolio_media_*.tar.gz" "proj_portfolio_media_latest.tar.gz"

  # Redis is optional state; keep short daily retention only.
  find "$BACKUP_DIR/redis" -name 'proj_portfolio_redis_*.rdb' -mtime +"$BACKUP_RETENTION_DAYS" ! -name 'proj_portfolio_redis_latest.rdb' -delete 2>/dev/null || true
}

verify_mongodb_backup() {
  local dump_path="$1"
  log "Verifying MongoDB backup integrity (mongorestore --dryRun)"
  gunzip -c "$dump_path" | compose exec -T mongodb sh -c \
    'exec mongorestore --username "$MONGO_INITDB_ROOT_USERNAME" --password "$MONGO_INITDB_ROOT_PASSWORD" --authenticationDatabase admin --archive --dryRun' \
    >/dev/null
}

# Host Telegram notify — does not require the API container.
notify_result() {
  local status="$1"
  local detail="${2:-}"
  local text token chat_id http_code

  if [[ "$BACKUP_NOTIFY" != "true" ]]; then
    return 0
  fi

  token="${TELEGRAM_BOT_CHAT_TOKEN:-}"
  chat_id="${TELEGRAM_ALLOWED_USER_ID:-}"
  if [[ -z "$token" || -z "$chat_id" ]]; then
    log "WARNING: BACKUP_NOTIFY=true but TELEGRAM_BOT_CHAT_TOKEN or TELEGRAM_ALLOWED_USER_ID unset"
    return 0
  fi

  if [[ "$status" == "success" ]]; then
    text="<b>DB maintenance OK</b>\n${detail}"
  else
    text="<b>DB maintenance FAILED</b>\n${detail}"
  fi

  http_code="$(curl -sS -o /dev/null -w '%{http_code}' \
    --max-time 10 \
    -X POST "https://api.telegram.org/bot${token}/sendMessage" \
    --data-urlencode "chat_id=${chat_id}" \
    --data-urlencode "text=${text}" \
    --data-urlencode "parse_mode=HTML" \
    --data-urlencode "disable_web_page_preview=true" \
    || true)"

  if [[ "$http_code" != "200" ]]; then
    log "WARNING: Telegram notify failed (HTTP ${http_code:-curl-error})"
  fi
}

write_last_success() {
  mkdir -p "$BACKUP_DIR"
  date -u +"%Y-%m-%dT%H:%M:%SZ" >"$LAST_SUCCESS_PATH"
}

rotate_backup_log() {
  local log_path="$BACKUP_LOG_PATH"
  local size=0

  mkdir -p "$(dirname "$log_path")"
  if [[ ! -f "$log_path" ]]; then
    return 0
  fi
  size="$(stat -f %z "$log_path" 2>/dev/null || stat -c %s "$log_path" 2>/dev/null || echo 0)"
  if (( size <= BACKUP_LOG_MAX_BYTES )); then
    return 0
  fi
  # Cron keeps the old inode open; next append opens the new file.
  mv -f "$log_path" "${log_path}.1"
  log "Rotated backup log (>${BACKUP_LOG_MAX_BYTES} bytes) to ${log_path}.1"
}

# Alert if LAST_SUCCESS is missing or older than BACKUP_STALE_HOURS.
check_stale() {
  load_env_notify
  mkdir -p "$BACKUP_DIR"

  local now_ts stamp_ts age_hours detail
  now_ts="$(date -u +%s)"

  if [[ ! -f "$LAST_SUCCESS_PATH" ]]; then
    detail="LAST_SUCCESS missing under ${BACKUP_DIR} (stale>${BACKUP_STALE_HOURS}h)"
    log "ERROR: $detail"
    notify_result failure "$detail"
    exit 1
  fi

  stamp_ts="$(date -u -j -f "%Y-%m-%dT%H:%M:%SZ" "$(tr -d '[:space:]' <"$LAST_SUCCESS_PATH")" +%s 2>/dev/null \
    || date -u -d "$(tr -d '[:space:]' <"$LAST_SUCCESS_PATH")" +%s 2>/dev/null \
    || echo 0)"
  if [[ "$stamp_ts" -le 0 ]]; then
    detail="LAST_SUCCESS unreadable under ${BACKUP_DIR}"
    log "ERROR: $detail"
    notify_result failure "$detail"
    exit 1
  fi

  age_hours=$(( (now_ts - stamp_ts) / 3600 ))
  if (( age_hours > BACKUP_STALE_HOURS )); then
    detail="LAST_SUCCESS age=${age_hours}h exceeds BACKUP_STALE_HOURS=${BACKUP_STALE_HOURS}"
    log "ERROR: $detail"
    notify_result failure "$detail"
    exit 1
  fi

  log "Backup stamp fresh (age=${age_hours}h, limit=${BACKUP_STALE_HOURS}h)"
}

# Optional offsite copy after local verify. Operator supplies the full command
# (e.g. rsync without --delete). Fail the run if it exits non-zero so Telegram
# notify sees failure.
run_offsite_backup() {
  if [[ -z "$BACKUP_OFFSITE_CMD" ]]; then
    if [[ "$BACKUP_REQUIRE_OFFSITE" == "true" ]]; then
      fail "BACKUP_REQUIRE_OFFSITE=true but BACKUP_OFFSITE_CMD is empty"
    fi
    log "WARNING: BACKUP_OFFSITE_CMD unset — local disk only (not durable). Set it for prod, or BACKUP_REQUIRE_OFFSITE=true to fail closed."
    return 0
  fi
  log "Running offsite backup: $BACKUP_OFFSITE_CMD"
  bash -c "$BACKUP_OFFSITE_CMD" || fail "offsite backup failed"
}

acquire_lock() {
  if command -v flock >/dev/null 2>&1; then
    exec 200>"${BACKUP_DIR}/.db_maintenance.flock"
    flock -n 200 || fail "db_maintenance already running"
    return 0
  fi
  if ! mkdir "$LOCK_DIR" 2>/dev/null; then
    fail "db_maintenance already running (lock: $LOCK_DIR)"
  fi
}

release_lock() {
  if [[ -d "$LOCK_DIR" ]]; then
    rmdir "$LOCK_DIR" 2>/dev/null || true
  fi
}

run_maintenance() {
  load_env
  mkdir -p "$BACKUP_DIR/mongodb" "$BACKUP_DIR/redis" "$BACKUP_DIR/media" logs

  rotate_backup_log

  acquire_lock
  trap release_lock EXIT

  local stamp mongo_dump_path detail
  stamp="$(date +"%Y-%m-%d_%H%M")"
  detail="stamp=${stamp}"

  trap 'release_lock; notify_result failure "${detail:-unexpected error}"' ERR

  ensure_stack_ready

  mongo_dump_path="$(backup_mongodb "$stamp")"
  backup_redis "$stamp"
  backup_media "$stamp"
  verify_mongodb_backup "$mongo_dump_path"
  rotate_backups
  run_offsite_backup

  write_last_success
  log "DB maintenance completed successfully"
  notify_result success "$detail"
}

run_migrate_only() {
  load_env
  mkdir -p "$BACKUP_DIR" logs
  acquire_lock
  trap release_lock EXIT
  ensure_stack_ready
  run_migrate
}

main() {
  local action=""
  while (( $# > 0 )); do
    case "$1" in
      -f)
        if (( $# < 2 )) || [[ -z "$2" ]]; then
          fail "-f requires a compose file path"
        fi
        CLI_COMPOSE_FILES+=("$2")
        shift 2
        ;;
      --check-stale|--migrate)
        if [[ -n "$action" ]]; then
          fail "multiple actions specified: $action and $1"
        fi
        action="$1"
        shift
        ;;
      *)
        fail "unknown argument: $1 (use [-f <compose-file>]... [--check-stale|--migrate])"
        ;;
    esac
  done

  case "$action" in
    --check-stale)
      check_stale
      ;;
    --migrate)
      run_migrate_only
      ;;
    "")
      run_maintenance
      ;;
  esac
}

main "$@"
