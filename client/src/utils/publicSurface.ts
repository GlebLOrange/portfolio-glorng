/** Build-time public surface. Unset locally keeps the full site. */
export const isResumeSurface = import.meta.env.VITE_PUBLIC_SURFACE === "resume";

/** Dynamic showcase surface governed by swarm-board /api/status/portfolio-tools (fails closed to resume). */
export const isManagedSurface = import.meta.env.VITE_PUBLIC_SURFACE === "managed";

/** Any production-constrained public surface (static resume or managed showcase). */
export const isConstrainedSurface = isResumeSurface || isManagedSurface;

/** Paths always allowed on resume or managed surfaces. */
export function isResumeAllowedPath(path: string): boolean {
  return path === "/" || path === "/privacy";
}

const MANAGED_TOOL_PATH_PREFIXES: readonly { prefix: string; slug: string; exact?: boolean }[] = [
  { prefix: "/calculator", slug: "calculator", exact: true },
  { prefix: "/tools/calculator", slug: "calculator", exact: true },
  { prefix: "/password-generator", slug: "password-generator", exact: true },
  { prefix: "/qr-generator", slug: "qr-generator", exact: true },
  { prefix: "/weather", slug: "weather", exact: true },
  { prefix: "/time-date-weather-location", slug: "weather", exact: true },
  { prefix: "/clocks", slug: "weather", exact: true },
  { prefix: "/shortener", slug: "url-shortener", exact: true },
  { prefix: "/recipes", slug: "recipes", exact: true },
  { prefix: "/reviews", slug: "reviews", exact: true },
  { prefix: "/feedback", slug: "reviews", exact: true },
  { prefix: "/tools/send-email", slug: "send-email", exact: true },
  { prefix: "/expenses", slug: "expenses", exact: true },
  { prefix: "/expense-calculator", slug: "expenses", exact: true },
  { prefix: "/data-extract", slug: "data-extract", exact: true },
  { prefix: "/file-share", slug: "file-share", exact: true },
  { prefix: "/health-checker", slug: "health-checker", exact: true },
  { prefix: "/admin/ai-chat", slug: "ai-chat", exact: true },
  { prefix: "/news", slug: "news" },
];

/** Map a public SPA path to its catalog slug on managed surfaces, or null if not a public demo tool. */
export function managedRouteToolSlug(path: string): string | null {
  const normalized = path.length > 1 ? path.replace(/\/+$/, "") : path;
  for (const entry of MANAGED_TOOL_PATH_PREFIXES) {
    if (entry.exact) {
      if (normalized === entry.prefix) return entry.slug;
    } else if (normalized === entry.prefix || normalized.startsWith(`${entry.prefix}/`)) {
      return entry.slug;
    }
  }
  return null;
}
