# Gleb.Y brand mark

Primary mark: ash-peach knight crest (logo). Site icon: document + pencil (favicon). Transparent ground.

Working SVG copies under this folder are legacy gear marks. Live chrome uses the raster set in `client/public/`.

## Live use

- App chrome: [`SiteLogo.vue`](../../src/components/brand/SiteLogo.vue) uses `/brand/gy-logo-512.png` (dark) and `/brand/logo-light.png` (light).
- Browser favicon / touch icons: PNG/ICO under [`client/public/`](../../public/) (no SVG favicon).
- Social card: [`client/public/social-preview.png`](../../public/social-preview.png)

## Palette

| Role | Hex |
| --- | --- |
| Ash (dark surfaces) | `#E6E1E5` |
| Pale peach (dark surfaces) | `#F0C9A8` |
| Ash (light twin) | `#5C564E` |
| Peach (light twin) | `#B5683A` |

## Deployed (public)

| File | Use |
| --- | --- |
| `gy-logo-512.png` | Dark / hero logo |
| `logo-light.png` | Light-theme logo |
| `favicon-32x32.png` / `favicon-16x16.png` / `favicon.ico` / `apple-touch-icon.png` | Document site icon |

Also: `client/public/brand/`, `docs/public/`, `server/app/static/brand/gy-logo-512.png`.
