/** Chart palette — resolves CSS theme tokens at runtime (canvas needs concrete colors). */

const LIGHT_COLOR_VARS = [
  ["--color-accent-coral", "#09090b"],
  ["--color-status-success", "#047857"],
  ["--color-status-warning", "#925306"],
  ["--color-status-error", "#b91c1c"],
  ["--color-status-cyan", "#1d4ed8"],
  ["--color-surface-mid", "#71717a"],
] as const;

const DARK_COLOR_VARS = [
  ["--color-accent-coral", "#fafafa"],
  ["--color-status-success", "#34d399"],
  ["--color-status-warning", "#fbbf24"],
  ["--color-status-error", "#fca5a5"],
  ["--color-status-cyan", "#7dd3fc"],
  ["--color-surface-mid", "#a1a1aa"],
] as const;

export const CHART_FONT_FAMILY = "Inter, Segoe UI, system-ui, sans-serif";

function cssVar(name: string, fallback: string): string {
  if (typeof document === "undefined") return fallback;
  const value = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  return value || fallback;
}

/** Convert hex color to rgba() for Canvas fills; returns original value for non-hex formats. */
export function withAlpha(color: string, alpha: number): string {
  const hex = color.trim().replace(/^#/, "");
  if (/^[0-9a-f]{3}$/i.test(hex)) {
    const r = Number.parseInt(hex[0] + hex[0], 16);
    const g = Number.parseInt(hex[1] + hex[1], 16);
    const b = Number.parseInt(hex[2] + hex[2], 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
  if (/^[0-9a-f]{6}$/i.test(hex)) {
    const r = Number.parseInt(hex.slice(0, 2), 16);
    const g = Number.parseInt(hex.slice(2, 4), 16);
    const b = Number.parseInt(hex.slice(4, 6), 16);
    return `rgba(${r}, ${g}, ${b}, ${alpha})`;
  }
  return color;
}

export type ChartTheme = {
  colors: string[];
  background: string;
  grid: string;
  text: string;
  defaults: {
    responsive: boolean;
    maintainAspectRatio: boolean;
    plugins: {
      legend: {
        labels: {
          color: string;
          font: { family: string; size: number };
        };
      };
    };
    scales: {
      x: {
        ticks: { color: string; font: { family: string; size: number } };
        grid: { color: string };
      };
      y: {
        ticks: { color: string; font: { family: string; size: number } };
        grid: { color: string };
      };
    };
  };
};

/** Resolve chart colors/options from current CSS variables (call when painting). */
export function resolveChartTheme(): ChartTheme {
  const isDark =
    typeof document !== "undefined" &&
    document.documentElement.getAttribute("data-theme") === "dark";
  const paletteVars = isDark ? DARK_COLOR_VARS : LIGHT_COLOR_VARS;
  const colors = paletteVars.map(([name, fallback]) => cssVar(name, fallback));
  const background = cssVar("--color-surface-dark", isDark ? "#09090b" : "#ffffff");
  const text = cssVar("--color-surface-mid", isDark ? "#a1a1aa" : "#71717a");
  // Use hairline border token so gridlines remain visible in both light and dark modes.
  const grid = cssVar("--color-surface-border", isDark ? "#27272a" : "#e4e4e7");

  return {
    colors,
    background,
    grid,
    text,
    defaults: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          labels: {
            color: text,
            font: { family: CHART_FONT_FAMILY, size: 11 },
          },
        },
      },
      scales: {
        x: {
          ticks: {
            color: text,
            font: { family: CHART_FONT_FAMILY, size: 10 },
          },
          grid: { color: grid },
        },
        y: {
          ticks: {
            color: text,
            font: { family: CHART_FONT_FAMILY, size: 10 },
          },
          grid: { color: grid },
        },
      },
    },
  };
}
