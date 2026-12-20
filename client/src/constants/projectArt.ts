/** Registered inline SVG architecture diagram variants for resume case studies. */
export type ProjectDiagramKind = "cookie-auth-csrf" | "ssrf-safe-fetch" | "fallback";

/** Known resume project slugs → inline Vue SVG architecture diagram key. */
export const PROJECT_DIAGRAM_BY_SLUG: Readonly<Record<string, ProjectDiagramKind>> = {
  "cookie-auth-csrf": "cookie-auth-csrf",
  "ssrf-safe-fetch": "ssrf-safe-fetch",
};

/** Resolve the inline architecture diagram component key for a project slug. */
export function projectDiagramKind(slug: string): ProjectDiagramKind {
  return PROJECT_DIAGRAM_BY_SLUG[slug] ?? "fallback";
}
