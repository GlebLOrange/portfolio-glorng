import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { describe, expect, it } from "vitest";
import { THEME_COLOR } from "./themeColors";

const root = resolve(__dirname, "../..");
const css = readFileSync(resolve(root, "src/styles/main.css"), "utf8");
const html = readFileSync(resolve(root, "index.html"), "utf8");

function block(selector: string): string {
  const start = css.indexOf(selector);
  if (start === -1) throw new Error(`missing selector: ${selector}`);
  return css.slice(start, css.indexOf("\n}", start));
}
function token(b: string, name: string, seen = new Set<string>()): string {
  if (seen.has(name)) throw new Error(`cyclic token: ${name}`);
  seen.add(name);
  const hex = b.match(new RegExp(`--palette-${name}:\\s*(#[0-9a-fA-F]{6})`));
  if (hex) return hex[1];
  const alias = b.match(new RegExp(`--palette-${name}:\\s*var\\(--palette-([a-z0-9-]+)\\)`));
  if (alias) return token(b, alias[1], seen);
  throw new Error(`missing ${name}`);
}
function lum(hex: string): number {
  const c = [1, 3, 5]
    .map((i) => parseInt(hex.slice(i, i + 2), 16) / 255)
    .map((v) => (v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2];
}
function ratio(a: string, b: string): number {
  const [x, y] = [lum(a), lum(b)];
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}
function mix(fg: string, bg: string, alpha: number): string {
  const ch = (hex: string, i: number) => parseInt(hex.slice(i, i + 2), 16);
  const blend = (i: number) =>
    Math.round(ch(fg, i) * alpha + ch(bg, i) * (1 - alpha))
      .toString(16)
      .padStart(2, "0");
  return `#${blend(1)}${blend(3)}${blend(5)}`;
}

const themes = { light: block(":root,"), dark: block('html[data-theme="dark"] {') };
const surfaces = ["surface-dark", "surface-card", "surface-grid"] as const;
const foregrounds = [
  "surface-light",
  "surface-muted",
  "tertiary",
  "status-success",
  "status-cyan",
  "status-warning",
  "status-error",
] as const;

describe("theme tokens", () => {
  for (const [name, b] of Object.entries(themes)) {
    it(`${name}: foreground and status text meet AA on page, card, and grid`, () => {
      for (const fg of foregrounds) {
        const fgHex = token(b, fg);
        for (const surface of surfaces) {
          expect(
            ratio(fgHex, token(b, surface)),
            `${name} ${fg} on ${surface}`,
          ).toBeGreaterThanOrEqual(4.5);
        }
      }
    });

    it(`${name}: on-primary meets AA on primary and tertiary meets AA on 12% primary wash`, () => {
      const primary = token(b, "primary");
      const onPrimary = token(b, "on-primary");
      const tertiary = token(b, "tertiary");

      expect(ratio(onPrimary, primary), `${name} on-primary on primary`).toBeGreaterThanOrEqual(
        4.5,
      );
      for (const surface of surfaces) {
        const wash = mix(primary, token(b, surface), 0.12);
        expect(
          ratio(tertiary, wash),
          `${name} tertiary on 12% primary over ${surface}`,
        ).toBeGreaterThanOrEqual(4.5);
      }
    });

    it(`${name}: field-select-chevron stroke matches surface-muted`, () => {
      const mutedEncoded = `%23${token(b, "surface-muted").slice(1).toLowerCase()}`;
      const chevronBlock =
        name === "light"
          ? block("@utility field-select-chevron {")
          : block('html[data-theme="dark"] .field-select-chevron {');
      expect(chevronBlock).toContain(`stroke='${mutedEncoded}'`);
    });

    it(`${name}: theme-color matches constant and index.html`, () => {
      const c = THEME_COLOR[name as "dark" | "light"];
      expect(token(b, "theme-color")).toBe(c);
      expect(html).toContain(c);
    });
  }
});
