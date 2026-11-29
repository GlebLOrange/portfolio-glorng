/** Build-time public surface. Unset locally keeps the full site. */
export const isResumeSurface = import.meta.env.VITE_PUBLIC_SURFACE === "resume";

/** Paths allowed when `VITE_PUBLIC_SURFACE=resume`. */
export function isResumeAllowedPath(path: string): boolean {
  return path === "/" || path === "/privacy";
}
