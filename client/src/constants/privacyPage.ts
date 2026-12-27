/** Typed privacy-policy copy for `/privacy`. Conditionals stay in the Vue page. */

export type PrivacyCookieCopy = {
  both: string;
  analytics: string;
  monitoring: string;
  essential: string;
};

export type PrivacyHighlight = {
  id: string;
  label: string;
  detail: string;
};

export type PrivacyBrowserRow = {
  name: string;
  purpose: string;
  category: "necessary" | "on device" | "analytics" | "monitoring";
  duration: string;
};

export type PrivacyServerRow = {
  name: string;
  stored: string;
  kept: string;
};

export type PrivacyServiceItem = {
  id: string;
  label: string;
  badge: string;
  href?: string;
  detail: string;
};

export const PRIVACY_PAGE = {
  title: "privacy policy",
  updatedDate: "27.12.2026",
  intro:
    "This portfolio is run by one operator. Visitors browse without an account. Signed-in use is for the operator (and any accounts they create); that stores more on this server.",
  highlights: [
    {
      id: "accounts",
      label: "no tracking by default",
      detail:
        "Visitors browse without an account. Optional analytics and browser error tracking stay off unless you opt in.",
    },
    {
      id: "hosting",
      label: "EU-hosted, single operator",
      detail:
        "Hosted on Hetzner in the EU behind Cloudflare. Data is never sold or shared with ad networks.",
    },
    {
      id: "controls",
      label: "change anytime",
      detail: "Update or withdraw optional cookie consent at any moment using the controls below.",
    },
  ] satisfies PrivacyHighlight[],
  cookie: {
    both: "Analytics and error monitoring only run if you've given consent.",
    analytics: "Analytics only runs if you've given consent.",
    monitoring: "Error monitoring only runs if you've given consent.",
    essential: "This build uses essential cookies only.",
  } satisfies PrivacyCookieCopy,
  sections: {
    controls: "cookie & telemetry controls",
    browser: "this browser",
    server: "this server",
    other: "other services",
    contact: "ask for a change",
  },
  browserColumns: ["name", "purpose", "category", "duration"],
  serverColumns: ["name", "what is stored", "kept"],
  browserRows: [
    {
      name: "access_token",
      purpose: "Signed-in session access JWT (HttpOnly).",
      category: "necessary",
      duration: "default 30 minutes",
    },
    {
      name: "refresh_token",
      purpose: "Keeps your session active after access expiry (HttpOnly).",
      category: "necessary",
      duration: "default 7 days",
    },
    {
      name: "cc_cookie",
      purpose: "Stores your cookie consent preferences.",
      category: "necessary",
      duration: "about 6 months",
    },
    {
      name: "local notes",
      purpose:
        "Theme, guest weather cities, guest QR codes, and guest short links in localStorage. Logged-in weather cities move to the account instead.",
      category: "on device",
      duration: "until you clear them",
    },
  ] satisfies PrivacyBrowserRow[],
  analyticsRow: {
    name: "_ga / _ga_*",
    purpose:
      "Distinguishes unique visitors (Firebase Analytics). Loads only after analytics consent.",
    category: "analytics",
    duration: "2 years",
  } satisfies PrivacyBrowserRow,
  monitoringRow: {
    name: "sentry-* / sentryReplaySession",
    purpose:
      "Error tracking and performance monitoring (cookies / sessionStorage). Loads only after monitoring consent.",
    category: "monitoring",
    duration: "session",
  } satisfies PrivacyBrowserRow,
  serverRows: [
    {
      name: "account",
      stored: "Email, display name, timezone, preferences, and password hash for signed-in users.",
      kept: "until the account is deleted",
    },
    {
      name: "messages",
      stored: "Feedback submissions: email, theme, message text, status, and timestamps.",
      kept: "until deleted by the operator",
    },
    {
      name: "rate limits",
      stored: "Client IP used as a Redis key to throttle abuse. Not a visitor profile.",
      kept: "short windows (minutes to hours)",
    },
    {
      name: "server crash logs",
      stored: "Scrubbed backend exception traces (no cookies, no default PII) to diagnose outages.",
      kept: "up to 30 days",
    },
  ] satisfies PrivacyServerRow[],
  infrastructureServices: [
    {
      id: "cloudflare",
      label: "Cloudflare",
      badge: "edge",
      href: "https://www.cloudflare.com/privacypolicy/",
      detail: "TLS termination, Tunnel routing, and DDoS/WAF protection at the network edge.",
    },
    {
      id: "hetzner",
      label: "Hetzner",
      badge: "EU hosting",
      href: "https://www.hetzner.com/legal/privacy-policy/",
      detail: "EU-based VPS infrastructure running the site container and Redis rate limiter.",
    },
    {
      id: "sentry-server",
      label: "Sentry (server)",
      badge: "server-only · no PII",
      href: "https://sentry.io/privacy/",
      detail: "backend crash reporting with PII collection disabled and zero browser cookies.",
    },
  ] satisfies PrivacyServiceItem[],
  otherServices: [
    {
      id: "wttr",
      label: "wttr.in",
      badge: "proxied",
      href: "https://wttr.in/:help",
      detail:
        "weather and local time for cities you look up (proxied through this site's API; your browser does not call wttr.in directly).",
    },
    {
      id: "donations",
      label: "donations",
      badge: "external",
      detail:
        "payment buttons may send you to Stripe, PayPal, or Patreon. Card data stays with those providers; this site does not store donation payment details.",
    },
  ] satisfies PrivacyServiceItem[],
  analyticsService: {
    id: "firebase",
    label: "Firebase Analytics",
    badge: "consent-gated",
    href: "https://policies.google.com/privacy",
    detail: "anonymous usage statistics, only after analytics consent.",
  } satisfies PrivacyServiceItem,
  monitoringService: {
    id: "sentry",
    label: "Sentry (browser)",
    badge: "consent-gated",
    href: "https://sentry.io/privacy/",
    detail: "client error and performance monitoring, only after monitoring consent.",
  } satisfies PrivacyServiceItem,
  rights: [
    "Withdraw or change optional analytics and monitoring consent anytime via cookie settings.",
    "Request access to, correction of, or deletion of any personal data described on this page.",
  ],
  contact: {
    heading: "ask for a change",
    body: "Contact is how to ask for deletion or a change to feedback or account data.",
  },
} as const;

/** Resume-only public surface: visitors browse the CV without accounts or tools. */
export const PRIVACY_PAGE_RESUME = {
  ...PRIVACY_PAGE,
  updatedDate: "27.12.2026",
  intro: "This portfolio is run by one operator. Visitors browse the public CV without an account.",
  highlights: [
    {
      id: "accounts",
      label: "no accounts, no ads",
      detail:
        "Browse the public CV with zero sign-up. Optional analytics and browser error tracking stay off unless you opt in.",
    },
    {
      id: "hosting",
      label: "EU-hosted, single operator",
      detail:
        "Hosted on Hetzner in the EU behind Cloudflare. Visitor data is never sold or profiled.",
    },
    {
      id: "controls",
      label: "change anytime",
      detail: "Update or withdraw optional cookie consent at any moment using the controls below.",
    },
  ] satisfies PrivacyHighlight[],
  browserRows: [
    {
      name: "cc_cookie",
      purpose: "Stores your cookie consent preferences.",
      category: "necessary",
      duration: "about 6 months",
    },
    {
      name: "theme",
      purpose: "Remembers light or dark appearance in localStorage.",
      category: "on device",
      duration: "until you clear them",
    },
  ] satisfies PrivacyBrowserRow[],
  serverRows: [
    {
      name: "rate limits",
      stored: "Client IP used as a Redis key to throttle abuse. Not a visitor profile.",
      kept: "short windows (minutes to hours)",
    },
    {
      name: "server crash logs",
      stored: "Scrubbed backend exception traces (no cookies, no default PII) to diagnose outages.",
      kept: "up to 30 days",
    },
  ] satisfies PrivacyServerRow[],
  otherServices: [] as PrivacyServiceItem[],
  contact: {
    heading: "ask for a change",
    body: "Contact is how to ask for deletion or a change to data described on this page.",
  },
} as const;
