# Frontend

Vue 3 SPA served by Vite in development and built into static assets for production nginx.

## Stack

- Vue 3, TypeScript, Vite
- Pinia (auth, preferences)
- Vue Router
- Tailwind CSS
- Vitest + Playwright (E2E)

Source: [`client/`](../../client/).

## Routing

[`client/src/router/index.ts`](../../client/src/router/index.ts) defines public, auth, and admin routes.

| Area | Paths | Notes |
|------|-------|-------|
| Public | `/`, `/tools`, `/recipes`, `/news`, … | Portfolio and guest tools |
| Privacy | `/privacy` | Cookie and privacy copy from [`client/src/constants/privacyPage.ts`](../../client/src/constants/privacyPage.ts) |
| Not found | `/:pathMatch(.*)*` | Unknown paths; default and warm 404 copy from [`client/src/constants/notFoundPage.ts`](../../client/src/constants/notFoundPage.ts). `/pricing`, `/terms`, and `/signup` stay 404 warm copy (no public routes). |
| Auth | `/login`, `/settings`, … | `meta.requiresAuth` guards |
| Admin | `/admin`, `/admin/*` hub routes | Capability / superuser checks via `usePermissions` |
| Tools | `/tools`, `/expenses`, `/news`, … | Public catalog + capability-gated top-level tools |

Navigation guards restore session from cookies/storage and enforce `requiresSuperuser` on `/admin/users`.

## Auth state

[`client/src/stores/auth.ts`](../../client/src/stores/auth.ts) — login, refresh, logout, permission list. Tokens may be held in memory (Bearer) or HttpOnly cookies depending on environment.

Session restore and refresh logic: [`client/src/utils/authSession.ts`](../../client/src/utils/authSession.ts).

## Platform catalog

Admin dashboard tools come from `GET /api/platform/services`. Client mirror:

- [`client/src/platform/services.ts`](../../client/src/platform/services.ts)
- Parity test: [`client/src/platform/services.parity.test.ts`](../../client/src/platform/services.parity.test.ts)

Capability gating in UI: [`client/src/composables/usePermissions.ts`](../../client/src/composables/usePermissions.ts).

## Static files

| Path | Role |
|------|------|
| [`client/public/`](../../client/public/) | Portfolio web root (Vite). Canonical shared favicons and brand rasters. |
| [`docs/public/`](../../docs/public/) | Handbook web root (VitePress). Docs-only screenshots / OpenAPI plus matching favicon and brand copies. |
| [`server/app/static/`](../../server/app/static/) | Not HTTP. Resume PDF embeds `brand/gy-logo-512.png` from here (server image has no `client/`). |
| [`server/media/`](../../server/media/) | Gitignored uploads (`MEDIA_DIR`). Nginx serves `/media/`; `/media/shares/` stays private (404 at the edge). |

Do not put private uploads under `client/public` or `docs/public`. When changing a shared icon, update every root that ships it; `server/tests/test_public_brand_assets.py` checks the overlapping bytes.

## CSS bundle

Single global Tailwind bundle (`main.css` → `index-*.css`). Audit, budgets, and follow-ups: [Frontend CSS audit](/guide/frontend-css-audit). Production `build:check` runs `check-css-budget.mjs` (132 KB raw cap on entry CSS).

## Feature flags

Server flags are authoritative. Client `VITE_*` flags only hide UI:

- [`client/src/utils/featureFlags.ts`](../../client/src/utils/featureFlags.ts)
- AI chat/search, Firebase, Sentry toggles
- Cookie consent loads after first paint. A blocked Firebase or Sentry chunk is logged and does not show the generic crash toast.

## API calls

- Composables: `useApiAction`, `useCachedApi`, `streamingPost` (SSE for search chat)
- Dev proxy: `VITE_API_PROXY_TARGET` → API on :8000

## Security helpers (client)

| Utility | Purpose |
|---------|---------|
| [`safeUrl.ts`](../../client/src/utils/safeUrl.ts) | Safe hrefs for citations and redirects |
| [`safeImageSrc.ts`](../../client/src/utils/safeImageSrc.ts) | Image URL allowlist |
| [`sanitizeEmailHtml.ts`](../../client/src/utils/sanitizeEmailHtml.ts) | DOMPurify for email preview |

## Design system

Shared UI primitives live in `client/src/components/ui/` (`BaseButton`, `BaseInput`, `BaseDrawer`, `FilterBar`, …). List pages share `FilterBar`: filters on the left, search grows to fill leftover row space, trailing actions stay on the right. Coding standards for Vue/TS: path-triggered stubs in [`.cursor/rules/`](../../.cursor/rules/) and full guidance in [`.cursor/skills/`](../../.cursor/skills/) (`vue` and `client-ui`).

**Tool chrome:** `.page-tool-body` centers children; `CollapsibleUsageGuide` stays within `.page-tool-actions` width. Detailed tool pages host the workbench in [`ItemCard`](../../client/src/components/tools/ItemCard.vue): `sm` for calculator, `md` for password generator, `lg` for QR and send-email, `full` for list tools. Card height follows content. Keypad keys drop wide button padding so glyphs stay visible inside the compact card. Password actions sit under the value so the secret stays readable. QR fields stay full card width so values are not clipped. URL shortener hides clicks in the UI only (server still increments). Sitewide: every button gets an action-matching SVG (including calculator keys and ghost chrome; already icon-only controls stay as-is); inputs use visible labels, not aria/placeholder-only names. Default field labels sit on the top border, inset 8px from the left and overlapping 4px into the control. Field text and empty-state tips use `text-sm`.

**Tools hub:** Unified Zinc bento catalog (`ToolTileGrid` `presentation="public"`) grouped into static `utilities`, `content`, and (superuser-only) `server` sections on `/tools` (`body-width="full"`). Responsive 1 / 2 / 3 column cards with neutral grayscale surfaces, visible 1-line blurbs, hover/focus accent affordances, and route prefetching. `LiveEcosystemCard` renders below the catalog as supporting context (hidden when offline). Standalone tools open as public `PageShell` pages (tools breadcrumb, back to `/tools` from `md` up, `max-w-5xl`). Mobile uses the tools crumb and header menu instead of the fixed back button. Scroll-to-next and to-the-top are hidden below `lg`, and the shell drops the action-rail lane below `md`. Admin/server tiles render only for a superuser in non-managed mode. Route `meta.requiresAuth` for `/tools/send-email` is unchanged.

**Tool panels:** Tool pages keep `PageShell`; each workbench lives in a `*Panel` under `client/src/components/tools/` so a card can host the same inner shape. `/template-chart` remains a URL-only mock preview.

**Visual language:** Zinc grayscale, self-hosted Inter, JetBrains Mono accents, and a light default theme (`glorng-color-theme`). Light tokens: page `#ffffff`, ink `#09090b`, muted `#71717a`, surface `#fafafa`, hairline `#e4e4e7`. Dark rebuild: page `#09090b`, card `#18181b`, hairline `#27272a`, text `#fafafa`, muted `#a1a1aa`.

**Homepage hire path:** Public `/` section order is about → stack → projects → experience → contact ([`portfolioSections.ts`](../../client/src/constants/portfolioSections.ts)). Desktop in-page jumps use the pill section nav centered under the header; the scroll-down control stays on the right rail from `lg` up. From 1480px up, the portfolio body is `calc(72rem - 2.75rem)` and the header is 20px wider, so the logo and theme button sit 10px outside the card column, and the theme and scroll buttons sit on the header’s right edge. Mobile keeps section links in the menu. Header chrome keeps News / Tools / Login plus Copy email and Download CV. The header stays visible on `/` only (hide-on-scroll remains elsewhere).

## Local commands

```bash
cd client
npm run dev
npm run lint
npm run test
npm run build:check
npm run e2e          # needs API + preview server
npm run analyze      # bundle stats → dist/stats.html
```

## Related

- [API & tools](/reference/api-tools) — endpoints and capabilities
- [Security](/reference/security) — XSS, CSP, client hardening
- [Development](/guide/development) — ports and dev-lite workflow
