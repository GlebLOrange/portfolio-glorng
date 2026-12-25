# Configuration

Environment variable reference. Canonical template: [`.env.example`](../../.env.example) (dev and production blanks — there is no separate `.env.production.example`). Validation logic: [`server/app/settings.py`](../../server/app/settings.py).

Settings load order (later sources do not override earlier ones):

1. Constructor / init kwargs
2. **Process environment** (and Docker secrets under `/run/secrets` when present)
3. Dotenv file from `GLORNG_ENV_FILE` or repo-root `.env`

Copy for local dev:

```bash
cp .env.example .env
```

Keep `RUN_MIGRATIONS` / `RUN_SEED` in `.env` (or secrets) — avoid setting them in Compose `environment:` blocks so a shared compose file cannot accidentally re-seed production.

## App

| Variable | Default (example) | Purpose |
|----------|-------------------|---------|
| `APP_ENV` | `development` | `development`, `staging`, `production`, `test` |
| `PUBLIC_SURFACE` | `""` | Set to `resume` for CV-only `/sitemap.xml` (`/` + `/privacy`) and `/robots.txt` (`Disallow: /api`). Set automatically by `docker-compose.resume*.yml` |
| `APP_NAME` | `Gleb.Y` | Display name |
| `BASE_URL` | `http://localhost` | Absolute URL for links and redirects; production must be public HTTPS |
| `MEDIA_DIR` | `/app/media` | Uploaded file storage path |
| `CORS_ORIGINS` | localhost variants | Comma-separated allowed origins (required explicit list in production; no `*`) |
| `UNTRUSTED_URL_TOOLS_ENABLED` | `false` | Keep `false` in production unless you intentionally mount file-share / outbound health checker |
| `LOG_REQUESTS` | `false` (dev) / `true` (prod) | Log request start/complete; skipped for `/api/health` and `/api/ready` |
| `LOG_LEVEL` | `INFO` | Min level for stderr JSON logs (DEBUG/INFO/WARNING/ERROR) |
| `LOG_REQUEST_BODIES` | `false` | Log redacted JSON bodies (POST/PUT/PATCH); forbidden in production/staging |
| `APP_LOG_PERSIST_ENABLED` | `true` | Persist structured logs to MongoDB |
| `APP_LOG_PERSIST_MIN_LEVEL` | `WARNING` (dev) / `INFO` (prod) | Min level for DB log persistence |
| `APP_LOG_RETENTION_DAYS` | `30` | TTL for `app_logs` collection |

How to retain and browse app logs vs audit events: [Logging](/operations/logging).

## Database bootstrap

| Variable | Default | Purpose |
|----------|---------|---------|
| `ENABLE_MONGODB` | `true` | Primary datastore (required in staging/production) |
| `PRIMARY_DATABASE` | `mongodb` | Primary backend name (`mongodb`) |
| `RUN_MIGRATIONS` | `true` (dev) | Server-side migration on boot (dev only; prod uses `migrate` service) |
| `RUN_SEED` | `true` (dev) | Seed on server boot (dev only) |

## MongoDB

| Variable | Default | Purpose |
|----------|---------|---------|
| `MONGODB_USER`, `MONGODB_PASSWORD`, `MONGODB_DB` | — | Credentials and database name |
| `MONGODB_URL` | — | Connection string (Docker host `mongodb`) |
| `MONGODB_MAX_POOL_SIZE` | `10` | Motor `maxPoolSize` |
| `MONGODB_MIN_POOL_SIZE` | `0` | Motor `minPoolSize` |
| `MONGODB_MAX_IDLE_TIME_MS` | `60000` | Motor `maxIdleTimeMS` |
| `MONGODB_WAIT_QUEUE_TIMEOUT_MS` | `5000` | Motor `waitQueueTimeoutMS` |
| `MONGODB_CONNECT_TIMEOUT_MS` | `10000` | Motor `connectTimeoutMS` |
| `MONGODB_SERVER_SELECTION_TIMEOUT_MS` | `5000` | Motor `serverSelectionTimeoutMS` |

## Redis

| Variable | Purpose |
|----------|---------|
| `REDIS_PASSWORD` | Auth (min 16 chars in production) |
| `REDIS_URL` | Single Redis instance (`noeviction`): blacklist, rate limits, OAuth state, cache, Telegram FSM |
| `REDIS_CACHE_URL` | Optional separate cache Redis URL (empty = share `REDIS_URL`) |

## Auth & JWT

| Variable | Default | Purpose |
|----------|---------|---------|
| `JWT_SECRET` | — | **Required.** 32+ chars in production/staging (JWT signing only) |
| `FERNET_SECRET` | empty | OAuth token encryption at rest; required and distinct from `JWT_SECRET` in production/staging |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | Access token TTL |
| `JWT_REFRESH_TOKEN_EXPIRE_DAYS` | `7` | Refresh token TTL |
| `JWT_ALGORITHM` | `HS256` | Signing algorithm |

## Email

| Variable | Default | Purpose |
|----------|---------|---------|
| `EMAIL_BACKEND` | `console` | `console` or `smtp` |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM` | | SMTP settings when backend is `smtp` |

## Sentry

| Variable | Default | Purpose |
|----------|---------|---------|
| `SENTRY_ENABLED` | `false` | Opt-in for server/worker Sentry when `APP_ENV` is `development` or `test` (staging/production enable when DSN is set) |
| `SERVER_SENTRY_DSN` | | DSN |
| `SERVER_SENTRY_RELEASE` | | Release tag |

Client: `VITE_SENTRY_ENABLED=false` in `client/.env.development` (Vite DEV needs `VITE_SENTRY_ENABLED=true` + DSN). Prod builds stay on when a DSN is set unless `VITE_SENTRY_ENABLED=false`. See also commented `VITE_SENTRY_*` in `.env.example`.

## Telegram bot

Omit these on the resume-first cut (`make prod-resume` / `make prod-resume-cloudflare` do not start `todobot`). On full `make prod`, leaving `TELEGRAM_BOT_TO_DO_TOKEN` blank runs `todobot` in scheduler-only mode without Telegram polling.

| Variable | Purpose |
|----------|---------|
| `TELEGRAM_BOT_TO_DO_TOKEN` | Todobot token (`make dev-bot` / full `make prod`) |
| `TELEGRAM_BOT_CHAT_TOKEN` | Optional chat notifications |
| `TELEGRAM_ALLOWED_USER_ID` | Whitelist Telegram user ID |
| `TIMEZONE` | `Europe/Warsaw` — scheduling |
| `EXPENSE_DEFAULT_CURRENCY` | `PLN` |
| `TASK_INTAKE_AI_ENABLED` | AI-assisted task parsing in bot |
| `TASK_INTAKE_CONFIDENCE_THRESHOLD` | `0.7` |

## OAuth integrations

| Variable | Purpose |
|----------|---------|
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI` | Google Calendar |
| `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET`, `GITHUB_REDIRECT_URI` | GitHub OAuth |
| `GITHUB_ALLOWED_USERS` | Comma-separated GitHub usernames allowed to link |
| `GITHUB_PUBLIC_USERNAME` | Public repos widget |

## AI (Groq)

| Variable | Default | Purpose |
|----------|---------|---------|
| `GROQ_API_KEY` | | Required when AI features enabled |
| `GROQ_CHAT_MODEL` | `openai/gpt-oss-120b` | Model id |
| `GROQ_API_BASE_URL` | `https://api.groq.com/openai/v1` | API base URL |
| `AI_CHAT_ENABLED` | `true` | Admin AI chat |
| `AI_SEARCH_ENABLED` | `true` | Public search chat |
| `EXPENSES_ENABLED` | `false` | Expenses ledger + public calculator |
| `UNTRUSTED_URL_TOOLS_ENABLED` | `false` | Mount file-share and outbound health-checker |
| `UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED` | `false` | Required acknowledgement in production/staging when untrusted tools are enabled |

Client mirrors: `VITE_AI_CHAT_ENABLED`, `VITE_AI_SEARCH_ENABLED`.

## News ingest

| Variable | Default | Purpose |
|----------|---------|---------|
| `NEWS_INGEST_ENABLED` | `false` | Curated news worker |
| `NEWS_SOURCES_JSON` | `[]` | Source definitions |
| `NEWS_INGEST_MAX_ITEMS_PER_RUN` | `10` | Batch size |
| `NEWS_TELEGRAM_BOT_TOKEN`, `NEWS_TELEGRAM_CHANNEL_ID` | | Publish channel |

## Donations

| Variable | Purpose |
|----------|---------|
| `STRIPE_LINK` | Legacy donation link |
| `STRIPE_SECRET_KEY` | Checkout sessions |
| `STRIPE_WEBHOOK_SECRET` | Webhook signature |
| `STRIPE_DONATION_AMOUNT_CENTS`, `STRIPE_DONATION_CURRENCY` | Default amount |
| `STRIPE_CHECKOUT_SUCCESS_URL`, `STRIPE_CHECKOUT_CANCEL_URL` | Redirect URLs |
| `PAYPAL_DONATION_LINK`, `PATREON_LINK` | External links |
| `TELEGRAM_LINK`, `CRYPTO_BTC_ADDRESS`, `CRYPTO_ETH_ADDRESS` | Resume contact meta |

## Webhooks

| Variable | Purpose |
|----------|---------|
| `WEBHOOK_SECRETS` | JSON object `{"slug":"secret",...}` for `POST /api/webhooks/{slug}` (only `ping` is supported) |

## Weather

| Variable | Default | Purpose |
|----------|---------|---------|
| `WEATHER_DEFAULT_QUERY` | `Wroclaw` | API query |

## Seed / E2E

| Variable | Purpose |
|----------|---------|
| `ALLOWED_EMAIL` | Bootstrap admin email for `make seed-db` |
| `SEED_PASSWORD` | Admin password for seed |
| `E2E_EMAIL`, `E2E_PASSWORD` | Playwright credentials |

## Frontend build (Docker / Vite)

| Variable | Purpose |
|----------|---------|
| `VITE_PUBLIC_ORIGIN` | Public HTTPS origin baked into OG tags (compose falls back to `BASE_URL`) |
| `VITE_PUBLIC_SURFACE` | `resume` = CV-only SPA (nav + router). Unset locally for the full site. Set by `docker-compose.resume*.yml` |

## Frontend dev (host Vite)

Defaults in `client/.env.development`. `VITE_*` from repo-root `.env` are also applied (used for Firebase Analytics). Override via the `VITE_*` block in `.env.example`:

- `VITE_API_PROXY_TARGET` — API proxy target (`http://127.0.0.1:8000`)
- `VITE_BEHIND_NGINX` — set when using nginx dev-lite
- `VITE_FIREBASE_ENABLED` — `true` to allow Firebase Analytics init (also needs the IDs below)
- `VITE_FIREBASE_API_KEY` / `VITE_FIREBASE_AUTH_DOMAIN` / `VITE_FIREBASE_PROJECT_ID` / `VITE_FIREBASE_APP_ID` / `VITE_FIREBASE_MEASUREMENT_ID` — Firebase web app + GA measurement ID; baked into the client image on `make prod` / `make prod-resume` / `make prod-resume-cloudflare`. Leave empty to keep Analytics off. Consent still required at runtime.
- `VITE_SENTRY_*`, `VITE_AI_*` — other client feature toggles

## Backups

Used by [`scripts/db_maintenance.sh`](../../scripts/db_maintenance.sh). Dumps MongoDB (primary), Redis, and media.

| Variable | Default | Purpose |
|----------|---------|---------|
| `MONGODB_USER` / `MONGODB_PASSWORD` | — | Required for Mongo dump/verify |
| `REDIS_PASSWORD` | — | Required for Redis dump |
| `BACKUP_DIR` | `./backups` | Backup root |
| `BACKUP_RETENTION_DAYS` | `7` | Daily retention |
| `BACKUP_RETENTION_WEEKS` | `4` | Weekly Sunday keepers (Mongo/media) |
| `BACKUP_COMPOSE_FILE` | `docker-compose.prod.yml` | Compose file for backup |
| `BACKUP_NOTIFY` | `true` | Host Telegram notify on result |
| `BACKUP_STALE_HOURS` | `26` | Stale stamp threshold for `--check-stale` |
| `BACKUP_TIMEZONE` | `Europe/Warsaw` | Cron timezone |
| `BACKUP_OFFSITE_CMD` | | Shell command after verify (e.g. rsync without `--delete`); failure fails the run |
| `BACKUP_REQUIRE_OFFSITE` | `false` | When `true`, fail if `BACKUP_OFFSITE_CMD` is empty (prod) |
| `DB_MAINTENANCE_ENABLED` | `false` | Allow admin **backup** / **stale** to spawn the host script |
| `DB_MAINTENANCE_SCRIPT` | | Absolute path to `scripts/db_maintenance.sh` |
| `MAINTENANCE_SEED_ENABLED` | `false` | Allow admin **seed** when `APP_ENV=production` |
| `TURNSTILE_SITE_KEY` / `TURNSTILE_SECRET_KEY` | | Required for the admin maintenance panel |

Admin jobs (`backup`, `stale`, `sync`, `cleanup`, `seed`) email `ALLOWED_EMAIL` on completion. See [Backup & restore](/operations/backup-restore) and `/maintain`.

## Restore drill

Used by [`scripts/restore_drill.sh`](../../scripts/restore_drill.sh) (`make restore-drill`). Restores Mongo only into Compose project `glorng-drill` and extracts media into a spare directory.

| Variable | Default | Purpose |
|----------|---------|---------|
| `RESTORE_DRILL_FETCH_CMD` | | Optional host command that copies offsite dumps into `RESTORE_DRILL_FETCH_DIR` |
| `RESTORE_DRILL_FETCH_DIR` | `/tmp/glorng-restore-drill-fetch` | Spare directory populated by the fetch command |
| `RESTORE_DRILL_MONGO_PATH` | `BACKUP_DIR` latest Mongo archive | Explicit Mongo `.archive.gz`; wins over fetch and `BACKUP_DIR` defaults |
| `RESTORE_DRILL_MEDIA_PATH` | `BACKUP_DIR` latest media archive | Explicit media `.tar.gz`; wins over fetch and `BACKUP_DIR` defaults |
| `RESTORE_DRILL_MEDIA_DIR` | `/tmp/glorng-media-drill` | Spare extract directory; must not be live `MEDIA_DIR` |

## Swarm Board integration (optional)

Sanitized read-only proxies for `swarm-board`'s `/api/public/*` endpoints. Both fail closed when unset or unreachable (`available: false`, and `surface: "resume"` for portfolio tools).

| Variable | Default | Purpose |
|----------|---------|---------|
| `SWARM_BOARD_STATUS_URL` | _(empty)_ | Upstream `GET /api/public/status` URL (e.g. `http://host.docker.internal:8787/api/public/status` or `http://swarm-board:8787/api/public/status`) |
| `SWARM_BOARD_STATUS_TTL_SECONDS` | `15` | In-memory cache TTL for `/api/status/ecosystem` |
| `SWARM_BOARD_STATUS_TIMEOUT_SECONDS` | `2.0` | Upstream HTTP timeout for status proxy |
| `SWARM_BOARD_TOOLS_URL` | _(empty)_ | Upstream `GET /api/public/portfolio-tools` URL (driven by `config/catalog/portfolio-tools.yaml`) |
| `SWARM_BOARD_TOOLS_TTL_SECONDS` | `30` | In-memory cache TTL for `/api/status/portfolio-tools` |
| `SWARM_BOARD_TOOLS_TIMEOUT_SECONDS` | `2.0` | Upstream HTTP timeout for portfolio-tools proxy |

## Related

- [Security](/reference/security) — secret strength and production validation
- [Deployment](/operations/deployment)
- [Getting started](/guide/getting-started)
