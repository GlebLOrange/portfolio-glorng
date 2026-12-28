# Tools Production Roadmap

**Status:** Active delivery plan for the 7 curated CV demo tools governed by `~/projects/config/catalog/portfolio-tools.yaml` via `swarm-board` ([ADR 0003](/adr/0003-ecosystem-boundaries-cv-and-demo-tools)).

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

> **Out of scope for public CV showcase (ADR 0003):** `/admin/*` ops (`audit`, `app-logs`, `db-maintenance`, `feedback`, `search`, `news-sources`), `todobot`, and `template-chart`.

---

## Next Fixes Queue (Remaining Auth-Only Tools)

Queued in order of lowest operational/security risk first. Each tool receives a dedicated `/deslop` UI pass, `require_public_tool_enabled("<slug>")` backend guard, `locations.showcase.conf` allowlist, and `config/catalog/portfolio-tools.yaml` entry (`requiresAuth: true`):

| Queue Order | Tool Slug | Route | Gate & Dependencies | Planned Cleanup & Security Checks |
|---|---|---|---|---|
| **1 (Next)** | `file-share` | `/file-share` | Auth-only (`file-share:read/write`), currently behind `UNTRUSTED_URL_TOOLS_ENABLED`, filesystem/object uploads | Audit UI chrome and upload size/MIME/TTL feedback, verify signed/auth-only download policy (decide whether `/f/<token>` stays closed or token-gated at edge), wire managed gating + `locations.showcase.conf`. |
| **2** | `health-checker` | `/health-checker` | Auth-only (`health-checker:read/write`), currently behind `UNTRUSTED_URL_TOOLS_ENABLED`, outbound HTTP/SSL/DNS probes | Audit UI chrome and status/latency presentation, verify SSRF/private-IP blocking and rate limits before opening on managed showcase, wire managed gating + `locations.showcase.conf`. |
| **3** | `ai-chat` | `/admin/ai-chat` | Owner-only (`platform:superuser`), requires `GROQ_API_KEY` + `AI_CHAT_ENABLED` | Audit chat UI chrome, verify token/spend rate limits and graceful offline/missing-key state, wire managed gating + `locations.showcase.conf`. |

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

## Planned: Wave 5 — App-Scoped Dashboard Wiring (`swarm-board`)

> **Status:** Planned only (architecture & contract design; not implemented yet).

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
