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
| **Wave 4 (Deferred / Last)** | `url-shortener` | `/shortener` · `PageShell` + `ItemCard size="full"` | Auth-only DB + `/s/{code}` (guest = `localStorage`) | Redesign guest mode with explicit `"Local preview — sign in for live /s/ redirects"` framing, clarify Copy behavior, hide `clicks` column per [Frontend](/guide/frontend), fix `sm:mt-5` alignment hack; keep `/s/` closed at nginx unless auth-only live redirects are explicitly opened. |

> **Out of scope for public CV showcase (ADR 0003):** `/admin/*` ops (`audit`, `app-logs`, `db-maintenance`, `feedback`, `search`, `news-sources`), `expenses`, `todobot`, `template-chart`, and `UNTRUSTED_URL_TOOLS_ENABLED` tools (`file-share`, `health-checker`, `data-extract`, `email`, `ai-chat`).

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
