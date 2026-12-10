const BLOCKED_PROTOCOLS = new Set(["javascript:", "data:", "vbscript:"]);

/** Hostnames that must not be shortened (mirrors server redirect safety, no DNS). */
const BLOCKED_HOST_SUFFIXES = [".local", ".localhost", ".internal"] as const;
const LOCALHOST_NAMES = new Set(["localhost", "localhost.localdomain"]);
const IPV4_LITERAL = /^\d{1,3}(?:\.\d{1,3}){3}$/;

/** Prepend https:// when the value has no scheme. Does not invent www. */
export function ensureHttpsUrl(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return trimmed;
  const lower = trimmed.toLowerCase();
  if (lower.startsWith("http://") || lower.startsWith("https://")) return trimmed;
  if (trimmed.startsWith("//")) return `https:${trimmed}`;
  // Leave ftp:// etc. alone so the API can reject them.
  if (/^[a-z][a-z0-9+.-]*:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}

/**
 * Whether a URL is shortenable like the API allows (http(s), public hostname).
 * Syntactic only — no DNS. Rejects localhost, private IP literals, and raw IPs.
 */
export function isShortenablePublicUrl(raw: string): boolean {
  try {
    const parsed = new URL(ensureHttpsUrl(raw));
    if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
      return false;
    }
    if (parsed.username || parsed.password) {
      return false;
    }
    const host = (parsed.hostname || "").toLowerCase().replace(/\.$/, "");
    if (!host) {
      return false;
    }
    if (LOCALHOST_NAMES.has(host)) {
      return false;
    }
    if (BLOCKED_HOST_SUFFIXES.some((suffix) => host.endsWith(suffix))) {
      return false;
    }
    // Shortener rejects all IPv4 literals; IPv6 hostnames include ":".
    if (IPV4_LITERAL.test(host) || host.includes(":")) {
      return false;
    }
    return true;
  } catch {
    return false;
  }
}

/** Auth entry paths that must not be post-login redirect targets (avoids replace loops). */
const AUTH_ENTRY_PATHS = new Set([
  "/login",
  "/register",
  "/forgot-password",
  "/reset-password",
  "/verify-email",
  "/callback",
]);

/** Whether a URL is safe to use as a navigation href in chat source links. */
export function isSafeNavigationUrl(url: string): boolean {
  return safeNavigationHref(url) !== null;
}

function isAuthEntryPath(pathname: string): boolean {
  const normalized =
    pathname.length > 1 && pathname.endsWith("/") ? pathname.slice(0, -1) : pathname;
  return AUTH_ENTRY_PATHS.has(normalized);
}

/** Return a same-origin path for auth redirects, or a safe fallback. */
export function safeRedirectPath(value: unknown, fallback = "/tools"): string {
  if (typeof value !== "string") {
    return fallback;
  }

  const trimmed = value.trim();
  if (!trimmed) {
    return fallback;
  }

  try {
    const parsed = new URL(trimmed, window.location.origin);
    if (parsed.origin !== window.location.origin) {
      return fallback;
    }
    if (isAuthEntryPath(parsed.pathname)) {
      return fallback;
    }
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return fallback;
  }
}

/**
 * Return a safe href for in-app navigation, or null when the URL must not be linked.
 * Allows same-origin relative paths and same-origin or https absolute URLs.
 */
export function safeNavigationHref(url: string): string | null {
  const trimmed = url.trim();
  if (!trimmed) {
    return null;
  }

  if (trimmed.startsWith("/") && !trimmed.startsWith("//")) {
    return trimmed;
  }

  try {
    const parsed = new URL(trimmed, window.location.origin);
    if (BLOCKED_PROTOCOLS.has(parsed.protocol)) {
      return null;
    }
    if (parsed.origin === window.location.origin) {
      return `${parsed.pathname}${parsed.search}${parsed.hash}`;
    }
    if (parsed.protocol === "https:") {
      return parsed.href;
    }
  } catch {
    return null;
  }

  return null;
}

/**
 * Return a same-origin path for Vue Router links, or null when the URL must not be used.
 * Unlike safeNavigationHref, external https is rejected (in-app navigation only).
 */
export function safeRouterPath(url: string): string | null {
  const trimmed = url.trim();
  if (!trimmed) {
    return null;
  }

  if (trimmed.startsWith("/") && !trimmed.startsWith("//")) {
    return trimmed;
  }

  try {
    const parsed = new URL(trimmed, window.location.origin);
    if (BLOCKED_PROTOCOLS.has(parsed.protocol)) {
      return null;
    }
    if (parsed.origin !== window.location.origin) {
      return null;
    }
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return null;
  }
}

/** True when the href points off-site (external https link). */
export function isExternalHref(href: string): boolean {
  if (href.startsWith("/")) {
    return false;
  }
  try {
    return new URL(href).origin !== window.location.origin;
  } catch {
    return false;
  }
}
