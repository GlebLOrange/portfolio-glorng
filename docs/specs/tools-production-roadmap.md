# Tools Production Roadmap

**Status:** Active delivery plan for the curated CV demo & opt-in owner tools governed by `~/projects/config/catalog/portfolio-tools.yaml` via `swarm-board` ([ADR 0003](/adr/0003-ecosystem-boundaries-cv-and-demo-tools)), plus next-phase WIP extensions (`ai-chat` direction & two personal Telegram bots).

## Surface Modes & Hybrid Defense-in-Depth Gating

Production uses a 3-layer fail-closed gating model so tools can be promoted one wave at a time without exposing unfinished tools or admin endpoints:

| Mode | `PUBLIC_SURFACE` / `VITE_PUBLIC_SURFACE` | Nginx Edge | FastAPI Tool Routers | Vue SPA (`router`, `NavBar`, `ToolsPage`) |
|---|---|---|---|---|
| **Local dev** | `""` (unset) | `locations.conf` (all routes) | All mounted tools open | Full site (unchanged) |
| **Static resume** | `resume` | `locations.resume.conf` (CV + status only) | Public tool endpoints return `404` | Hard-locked to `/` and `/privacy` |
| **Managed showcase** | `managed` | `locations.showcase.conf` (wave-scoped allowlist) | `require_public_tool_enabled(slug)` checks cached `GET /api/public/portfolio-tools`; `404` if offline, `surface != "showcase"`, or slug disabled | `usePortfolioTools()` fails closed to `resume`; reveals `/tools` and only `enabled` tool slugs when `surface === "showcase"` |

### Control Plane Flow

1. Operator flips `surface: showcase` and individual `enabled: true` flags in `swarm-board` (`ToolsControlView`), committing to `config/catalog/portfolio-tools.yaml`.
2. `portfolio-glorng` FastAPI polls `SWARM_BOARD_TOOLS_URL` (`GET /api/public/portfolio-tools`) with a 30s TTL cache (`GET /api/status/portfolio-tools`), failing closed to `available=false, surface="resume"` on any error.
3. FastAPI tool routers enforce `require_public_tool_enabled(slug)` and the Vue SPA gates navigation, `/tools` tiles, and direct tool routes against the same state.
4. `nginx/locations.showcase.conf` only proxies API paths for shipped waves — future wave endpoints stay `404` at the edge even if toggled prematurely.

---

## Delivery Waves & Tool Audit Matrix

| Wave | Tool Slug | Route & Chrome | Dependencies | Readiness & Improvements |
|---|---|---|---|---|
| **Wave 0** | *(Foundation)* | `managed` surface + `locations.showcase.conf` | `swarm-board` `/api/public/portfolio-tools` | Wire `usePortfolioTools` singleton into router/nav/`ToolsPage`, add `require_public_tool_enabled` in FastAPI, add wave-scoped `locations.showcase.conf` + `docker-compose.showcase-tunnel.yml`. |
| **Wave 1 (First to Prod)** | `calculator` | `/calculator` · `PageShell` + `ItemCard size="sm"` | Zero DB, zero upstream APIs | Global keyboard listener (ignoring inputs/modifiers), typographic `×`/`÷`/`−` tape, copy-result button, subtle pending cue, icon-consistent `AC`/`delete` keys. |
| **Wave 1 (First to Prod)** | `password-generator` | `/password-generator` · `PageShell` + `ItemCard size="md"` | Zero DB, zero upstream APIs (`secrets`) | Drop redundant `ToolLayout`, replace HTTP-status badge classes on charset chips with Zinc/accent toggle tokens, add entropy/strength readout + length presets/slider, deduplicate generate button, add inline empty-charset helper. |
| **Wave 1 (First to Prod)** | `qr-generator` | `/qr-generator` · `PageShell` + `ItemCard size="lg"` | Zero DB for guests (`segno` inline SVG + `localStorage` library) | Drop redundant `ToolLayout`, replace admin skeleton/footer with `ListSkeleton`/`ListPaginationFooter`, add `"stored in this browser"` guest badge, add PNG download + Copy SVG + stale-preview cue + button icons. |
| **Wave 2 (Ready)** | `weather` | `/weather` · `PageShell` + flat city card grid | Redis + Open-Meteo (geocoding + forecast) + local `zoneinfo` | Migrated `server/app/services/weather.py` off `wttr.in` to Open-Meteo + local `WorldTimeService`; removed nested `ItemCard` wrapper, fixed form alignment, allowed 2+ char queries, added `°C`/`°F` toggle and feels-like/humidity/wind metrics; opened Wave 2 read-only weather paths in `locations.showcase.conf`. |
| **Wave 3 (Ready)** | `recipes` | `/recipes` · `PageShell` + `ItemCard size="full"` | MongoDB (public read) | Hidden empty `actions` column for public guests (`!canWrite`), swapped inline skeleton + admin footer for `ListSkeleton` + `ListPaginationFooter`, wired tag filter chips in `RecipeFilters.vue` (`GET /api/tools/recipes/tags`), opened Wave 3 read-only recipes paths in `locations.showcase.conf`. Verify seeded prod recipes before toggling `enabled: true`. |
| **Wave 3 (Ready)** | `news` | `/news`, `/news/:slug` · `PageShell` editorial (`full`) | MongoDB + scheduled ingest | Added tag filter chip bar in `NewsPage.vue` (`GET /api/tools/news/tags`) with accurate empty-state + clear-filter copy; opened read-only news + `/og/news/` paths in `locations.showcase.conf` while denying editorial/admin sub-routes at edge. Verify live prod ingest before toggling `enabled: true`. |
| **Wave 4 (Ready — Local Preview)** | `url-shortener` | `/shortener` · `PageShell` + `ItemCard size="full"` | Local preview in browser (`localStorage`); auth-only DB + `/s/{code}` stays closed at edge | Added explicit `"Local preview — codes stay in this browser and do not redirect via /s/"` notice and badge, clarified Copy aria-label/tooltip/toast (`"Copied original URL"` vs `"Copied short link"`), hid `clicks` column in UI per [Frontend](/guide/frontend), removed `sm:mt-5` alignment hack, swapped admin skeleton/footer for `ListSkeleton`/`ListPaginationFooter`; `/s/` remains `404` in `locations.showcase.conf`. |
| **Wave 5 (Ready)** | `reviews` · `send-email` | `/reviews` (public) · `/tools/send-email` (auth-only) | MongoDB + SMTP/Telegram notifications + single-owner auth (`ALLOWED_EMAIL`) | Added public `/reviews` showcase + moderated submission with dual admin notifications (HTML+plain email + Telegram), cleaned `send-email` with `?feedback_id=<id>` reply preload, restricted managed auth to single-owner `login`/`logout`/`change-password`, and audited auth pages. |
| **Wave 6 (Ready)** | `expenses` | `/expenses` · `PageShell` + flat bento `<Card>` panels (auth-only) | MongoDB + live FX rates (`EUR`/`USD`/`PLN`/`BYN`) | Dropped nested `ItemCard` wrapper, fixed duplicate `role="tabpanel"` ID on converter tab, decoupled converter tab from unused `useExpenseCalculator` state calls, made `useUserPreferences` local-only on constrained surfaces (avoiding `/auth/me/preferences` 404s), added display-currency switcher + read-only `canWrite` guards + `ListSkeleton`/`ListPaginationFooter`, wired `require_public_tool_enabled("expenses")` and Wave 6 allowlist in `locations.showcase.conf`. |
| **Wave 7 (Ready)** | `data-extract` | `/data-extract` · `PageShell` + flat bento `<Card>` panels (auth-only) | Pure in-process CSV/JSON/XML/delimited parsing (10 MB cap) + optional MongoDB staging batches | Dropped redundant `ToolLayout` & cramped `!w-max` card chrome, surfaced 10 MB upload limit + `clear` action + read-only notice, swapped `AdminListFooter` for `ListPaginationFooter`, fixed batch tile idle borders (`border-transparent`) & `44px` tap targets, added `scope="col"` / table `caption`, wired `require_public_tool_enabled("data-extract")` + Wave 7 `locations.showcase.conf` allowlist (`client_max_body_size 11m`). |
| **Wave 8 (Ready — Opt-in)** | `file-share` | `/file-share` · `PageShell` + flat bento `<Card>` panels (auth-only) | Filesystem uploads (`MEDIA_DIR/shares`) + MongoDB; requires `UNTRUSTED_URL_TOOLS_ENABLED=true` + `UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED=true` | Dropped nested `ItemCard`, swapped admin skeleton/footer for `ListSkeleton` + `ListPaginationFooter`, surfaced `100 MB` / `24h` / blocked-extension hint + client-side size validation + `clear` + direct download action + `canWrite` read-only guards, wired `require_public_tool_enabled("file-share")` on both CRUD and `/f/<code>` downloads (with `X-Content-Type-Options: nosniff`; `401` when `requiresAuth: true`), and opened Wave 8 `locations.showcase.conf` allowlist (`client_max_body_size 101m`). |
| **Wave 9 (Ready — Opt-in)** | `health-checker` | `/health-checker` · `PageShell` + flat bento `<Card>` panels (auth-only) | MongoDB + SSRF-hardened outbound HTTP/SSL/DNS probes (`url_safety.py`); requires `UNTRUSTED_URL_TOOLS_ENABLED=true` + `UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED=true` | Dropped nested `ItemCard`, swapped admin skeleton/footer for `ListSkeleton` + `ListPaginationFooter`, added `ConfirmDialog` before deleting monitors, added `canWrite` view-only banner + `44px` list targets + `border-transparent` idle state + table `caption`, added fail-closed `rate_limit_health_probe` (15/min) on monitor creation & manual checks, wired `require_public_tool_enabled("health-checker")` + Wave 9 `locations.showcase.conf` allowlist. |
| **Wave 10 (WIP — Private / Opt-in)** | `ai-chat` | `/admin/ai-chat` · `PageShell` + flat bento `<Card>` panels (owner-only, **never public API**) | Groq SSE stream (`platform:superuser`), requires `GROQ_API_KEY` + `AI_CHAT_ENABLED=true`, 5 msgs / 5 min fail-closed cap | Plumbing & UI hardened (inline offline/missing-key/disabled banners, Retry/Settings, `clear`, 5/5m limit, SSE-unbuffered `locations.showcase.conf`). **Product direction is WIP** — stays `enabled: false` until final role is chosen (see [WIP & Next-Phase Extensions](#wip--next-phase-extensions-ai-chat--two-personal-bots)). |

> **Out of scope for public CV showcase (ADR 0003):** `/admin/*` ops (`audit`, `app-logs`, `db-maintenance`, `feedback`, `search`, `news-sources`), `todobot`, `offline-inbox-bot`, and `template-chart`. Personal bots live as standalone sibling services wired to `swarm-board` + `config/catalog/services.yaml`.

---

## Opt-In Server Prerequisites (Waves 8–10)

All 14 catalog tools (`calculator` through `ai-chat`) are now wired end-to-end across `portfolio-glorng`, `nginx/locations.showcase.conf`, and `config/catalog/portfolio-tools.yaml`. Waves 8–10 default to `enabled: false` (`requiresAuth: true`) in `portfolio-tools.yaml` and require explicit server env opt-in before toggling on in `swarm-board`:

- **`file-share` & `health-checker`**: Require `UNTRUSTED_URL_TOOLS_ENABLED=true` and `UNTRUSTED_URL_TOOLS_EGRESS_ISOLATED=true` on the `portfolio-glorng` server container (otherwise routers are not mounted and stay `404`).
- **`ai-chat`**: Requires `AI_CHAT_ENABLED=true` and `GROQ_API_KEY` on the server container (owner `platform:superuser` only; 5 messages / 5 min fail-closed cap).

---

## Pre-Prod UI/UX Launch Gate (Every Tool)

Before flipping `enabled: true` for any tool in `swarm-board`, verify compliance with `.cursor/skills/client-ui/SKILL.md` and [Frontend](/guide/frontend):

1. **Chrome:** `PageShell` + single `ItemCard` (`sm`/`md`/`lg`/`full`), no redundant `ToolLayout`, no nested `<Card>` surfaces.
2. **Tokens & color:** Zinc grayscale + single primary accent; semantic status colors (`status-success|warning|error`) reserved strictly for status (never for neutral toggle chips); light + dark mode verified.
3. **Controls & icons:** `44px` (`h-11`) touch targets, visible focus rings (`FOCUS_RING_DEFAULT`), visible labels on inputs, matching SVGs on buttons, no emoji-as-icons.
4. **Data states:** Loading (`ListSkeleton` / inline busy cue), error (`ErrorState` / `role="alert"`), empty state copy accurate to visible controls, and clear local-browser framing whenever guest data uses `localStorage`.
5. **Surface isolation:** With `VITE_PUBLIC_SURFACE=managed` and `surface: resume`, `/` and `/privacy` stay clean and disabled tools return `NotFoundPage` (and `404` from FastAPI + Nginx).

---

## Operator Rollout Runbook (Wave 1)

1. Deploy `portfolio-glorng` with `docker-compose.showcase-tunnel.yml` (sets `PUBLIC_SURFACE=managed`, `VITE_PUBLIC_SURFACE=managed`, mounts `nginx/locations.showcase.conf`) and ensure `SWARM_BOARD_TOOLS_URL` reaches `swarm-board`.
2. Confirm fail-closed state before toggling: `GET /api/status/portfolio-tools` returns `surface: "resume"`, `/tools` and `/calculator` return 404.
3. In `swarm-board` → **Portfolio Tools**, switch surface to **Showcase** and enable `calculator`, `password-generator`, and `qr-generator` (leaving `weather`, `recipes`, `news`, `url-shortener` disabled).
4. Within 30s (TTL), verify `/tools` lists only the 3 Wave 1 utilities, each works end-to-end, and `/weather`, `/recipes`, `/news`, `/shortener`, and `/api/tools/qr-generator/library` remain `404`.

---

## App-Scoped Dashboard Wiring (`swarm-board`)

> **Status:** Implemented on `swarm-board` (`ai/app-ops-dashboard`) and paired with `config/catalog/services.yaml` (`toolControl`, `appLogsPath`, `auditPath`, `adminPaths`).

Per [ADR 0003](/adr/0003-ecosystem-boundaries-cv-and-demo-tools), operational surfaces belong in `swarm-board` (`~/projects/swarm-board`) backed by `~/projects/config/catalog/`. Instead of keeping admin links, settings, audit logs, app logs, and tool control scattered across disconnected tabs, each registered app in `config/catalog/services.yaml` should expose a unified **App Workspace** inside the `swarm-board` dashboard:

| Dashboard Panel (per App) | Source of Truth / Adapter | Scope & Behavior |
|---|---|---|
| **Admin URLs** | `config/catalog/services.yaml` (`dashboard.adminUrls[]`) | Curated internal/admin links per app (e.g., `portfolio-glorng` `/admin`, `/admin/users`, `/admin/news`, `/admin/feedback`, `/docs`), labeled by environment/kind. Private to `swarm-board`; never exposed on `/api/public/*`. |
| **Tool Control** | `config/catalog/portfolio-tools.yaml` (via `dashboard.toolControl`) | Inline surface (`resume` / `showcase`) and per-tool visibility toggles (`enabled`, `requiresAuth`) inside the app view, alongside quick status for `portfolio-glorng` and extensible to future apps. |
| **Settings** | `config/catalog/*` (`services.yaml`, `monitoring.json`, `backups.yaml`, app-specific manifests) | App-scoped GitOps settings editor (desired state, maintenance window, linked backup targets/retention, app feature flags) committing back to `config-settings`. |
| **App Logs** | `GET /api/control/apps/:serviceId/app-logs` + `GET /api/control/logs/:serviceId` | Two-tab log inspector scoped to the selected app: **Structured App Logs** (proxied over private network from e.g. `portfolio-glorng` `GET /api/tools/app-logs` with `level`, `request_id`, `message`, date range) + **Container Stdout** (existing Docker tail). |
| **Audit Logs** | `GET /api/control/apps/:serviceId/audit` | Unified per-app timeline merging `swarm-board` GitOps/control actions with app-emitted audit records (e.g. `portfolio-glorng` `GET /api/tools/audit` with `category`, `action`, `request_id`), cross-linking `request_id` directly into **App Logs**. |

### Security & Boundary Invariants

- **Private control plane only:** `adminUrls`, internal adapter endpoints, app logs, and audit trails are served exclusively on authenticated `swarm-board` `/api/control/*` routes and stripped from `/api/public/*` via `config/catalog/audit.yaml` (`publicApi.stripFields`).
- **Zero secrets in `config`:** Adapter auth tokens stay in `swarm-board` runtime env vars; `services.yaml` holds only declarative paths/capabilities.
- **Public showcase stays locked:** `portfolio-glorng` Nginx `locations.showcase.conf` continues returning `404` for `/admin/*`, `/api/tools/audit`, and `/api/tools/app-logs`; `swarm-board` reads telemetry over loopback/internal Docker networking only.

---

## WIP & Next-Phase Extensions (`ai-chat` & Two Personal Bots)

### 1. `ai-chat` — WIP (Final Direction Open, Private Only)

- **Hard constraint:** Never expose an open public LLM proxy API on `portfolio-glorng` (cost, abuse, and key-exposure risk). Keep `enabled: false` in `config/catalog/portfolio-tools.yaml` and restricted to owner auth (`platform:superuser` or private `swarm-board` behind Cloudflare Access) while product direction is decided.
- **Current baseline:** OpenAI-compatible SSE client in `server/app/services/ai_chat.py` (currently Groq-backed with token/cost logging), gated by `AI_CHAT_ENABLED`, `GROQ_API_KEY`, `require_admin`, and 5 msgs / 5 min fail-closed rate limit.
- **Candidate final directions (pick one before further buildout):**

| Option | Concept | Where it lives | Fit & Trade-offs |
|---|---|---|---|
| **A. Personal Multi-Model Router (OpenRouter / Groq / Ollama)** | Private chat UI + thin model router over OpenAI-compatible `/chat/completions` (OpenRouter for Claude/GPT/DeepSeek/Gemini, Groq for fast/free tier, optional local Ollama), with model selector, system-prompt presets, model allowlist, and daily/monthly USD spend cap using existing token/cost logging. | Private `swarm-board` tab (recommended) or owner-only `/admin/ai-chat` | Matches original OpenRouter router idea with minimal backend rework (OpenRouter uses the same SSE schema). Still zero public exposure. |
| **B. Private Ecosystem & Ops Copilot** | Grounded read-only assistant wired to your own private data: summarize `swarm-board` container logs/alerts/audit drift, triage Bot #2 offline inbox digests, query Bot #1 upcoming calendar/tasks, or draft replies for `/reviews` before `send-email`. | `swarm-board` (private control plane) | Highest daily utility that generic ChatGPT/Claude UIs cannot replicate because it has local read-only context. |
| **C. Retire / Keep Minimal Scratchpad** | Keep as a dormant private test bench or drop from `portfolio-glorng` completely to keep public CV runtime lean (`$0` LLM spend). | Removed or permanently disabled | Simplest maintenance if standalone LLM apps + IDE agents already cover general chat. |

---

### 2. Bot #1 — `todobot` (Message → Validate → Google Calendar → Delayed Stylized Notification)

- **Boundary (ADR 0003):** Personal workflow — do not expand inside public `portfolio-glorng` showcase. Reuse the existing Python/`aiogram` foundation in `portfolio-glorng/server/app/todobot/` + `server/app/workers/` and plan extraction into a standalone sibling service (e.g., `~/projects/personal-bots` or `~/projects/telegram-todobot`) registered in `config/catalog/services.yaml` and monitored by `swarm-board`.
- **Target End-to-End Pipeline:**
  1. **Receive & Authenticate:** Owner-only Telegram bot (`AllowedUserMiddleware` locked to `TELEGRAM_ALLOWED_USER_ID`). Accept both free-text one-shot messages (e.g. `"Dentist tomorrow 15:30 @ Clinic"`) and guided `/new`.
  2. **Parse, Validate & Clarify:** Deterministic NLP extraction (`todobot/utils/nlp.py`, with optional LLM fallback only when ambiguous) validating title, timezone-aware future date/time, duration, and reminder lead time (e.g. `-30m`, `-15m`, or exact time). Missing or ambiguous fields trigger a single inline-button clarification step (`OneShotCapture` FSM) before saving.
  3. **Persist & Sync to Google Calendar:** Idempotent write keyed by Telegram `message_id` → create task + scheduled reminder row → sync to Google Calendar via OAuth (`handlers/calendar.py` + retryable `process_sync_queue` so transient API errors never drop events) → reply with a structured confirmation card (title, formatted time, calendar link, reminder time, cancel/edit buttons).
  4. **Delayed Stylized Notification:** Durable DB-backed scheduler (`workers/scheduler.py` survives restarts) fires at `remind_at` and sends a stylized Telegram notification card (HTML/MarkdownV2 formatting: icon/header, bold title, local date/time + countdown, location/notes blockquote, calendar event link, and inline action buttons: `Done`, `Snooze +15m`, `Snooze +1h`, `Postpone`).
  5. **`swarm-board` Wiring:** Register in `config/catalog/services.yaml` (`runtime: docker`) for start/stop/restart, healthcheck, and container logs; replace `swarm-board/server/calendar-fixture.json` with live read-only calendar/task feed in `TasksCalendarView`.

---

### 3. Bot #2 — Offline Message Receiver / Drop-Box Bot (Plan Only)

- **Goal:** Capture messages arriving while you are offline and store them durably so nothing is lost and you can triage them later on your own schedule.
- **Boundary (ADR 0003):** Standalone private service (sibling repo or second container/entrypoint alongside `todobot` in `personal-bots`), registered in `config/catalog/services.yaml`, backed up to `~/projects/db/` via `config/catalog/backups.yaml`. Zero surface on `portfolio-glorng`.
- **Capture Mode Decision (decide before coding):**
  - **Mode A — Dedicated Bot Inbox (Recommended v1, Official Bot API):** Anyone (or you forwarding messages) sends to `@your_offline_inbox_bot` → bot stores the message and optionally sends a rate-limited away reply (*"Saved — I'll read this when I'm back online"*). Zero ToS risk, trivial deployment.
  - **Mode B — Telegram Business Bot (Official Bot API, requires Telegram Premium):** Attach the bot to your personal Telegram account to receive `business_message` updates automatically during offline/away hours — captures real personal DMs natively without userbot risk.
  - **Mode C — MTProto Userbot (Telethon/Pyrogram, Fallback Only):** Monitors personal account DMs when your account status is offline; no Premium needed, but carries session-handling and Telegram ToS sensitivity.
- **Storage & Data Model:**
  - **Primary store:** Lightweight SQLite (single volume) or shared MongoDB collection (`inbox_messages`), backed up automatically by `swarm-board` (`backups.yaml` → `~/projects/db/`).
  - **Fields:** `id`, `source` (`bot_dm` | `business_dm` | `forward`), `sender_id`, `sender_handle`, `sender_name`, `chat_id`, `telegram_message_id` (unique dedupe key), `received_at`, `text`, `media_type`, `media_file_id` (avoid bloating disk; optional local mirror under size cap), `status` (`unread` | `archived` | `promoted`), `tags`, `raw_meta`.
  - **Optional secondary export:** Daily append-only Markdown log (`inbox/YYYY-MM-DD.md`) for easy grep/archival.
- **Away-Mode Lifecycle & `swarm-board` Integration:**
  1. **Toggle Away Mode:** Controlled via bot command (`/offline [note]` / `/online`), quiet-hours schedule, or a toggle in `swarm-board`.
  2. **Capture & Guardrails:** Store incoming messages idempotently; enforce per-sender rate limit + media size cap; send at most one away auto-reply per sender per cooldown window (e.g. 1h) to avoid spam loops.
  3. **Return Digest & Triage:** Switching back to `/online` sends one consolidated Telegram digest (count + grouped senders/previews). Full triage lives in a private `swarm-board` Inbox panel (mark read, archive, filter, or **1-click promote** a message into Bot #1 `todobot` as a scheduled task/calendar event).
