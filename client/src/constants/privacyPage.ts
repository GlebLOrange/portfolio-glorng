/** Typed privacy-policy copy for `/privacy`. Conditionals stay in the Vue page. */

export type PrivacyCookieCopy = {
  both: string;
  analytics: string;
  monitoring: string;
  essential: string;
};

export type PrivacyBrowserRow = {
  name: string;
  purpose: string;
  category: string;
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
  href?: string;
  detail: string;
};

export const PRIVACY_PAGE = {
  title: "privacy policy",
  updatedDate: "20.12.2026",
  intro:
    "This portfolio is run by one operator. Visitors browse without an account. Signed-in use is for the operator (and any accounts they create); that stores more on this server.",
  cookie: {
    both: "Analytics and error monitoring only run if you've given consent.",
    analytics: "Analytics only runs if you've given consent.",
    monitoring: "Error monitoring only runs if you've given consent.",
    essential: "This build uses essential cookies only.",
  } satisfies PrivacyCookieCopy,
  sections: {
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
  ] satisfies PrivacyServerRow[],
  otherServices: [
    {
      id: "wttr",
      label: "wttr.in",
      href: "https://wttr.in/:help",
      detail:
        "weather and local time for cities you look up (proxied through this site's API; your browser does not call wttr.in directly).",
    },
    {
      id: "donations",
      label: "donations",
      detail:
        "payment buttons may send you to Stripe, PayPal, or Patreon. Card data stays with those providers; this site does not store donation payment details.",
    },
  ] satisfies PrivacyServiceItem[],
  analyticsService: {
    id: "firebase",
    label: "Firebase Analytics",
    href: "https://policies.google.com/privacy",
    detail: "anonymous usage statistics, only after analytics consent.",
  } satisfies PrivacyServiceItem,
  monitoringService: {
    id: "sentry",
    label: "Sentry",
    href: "https://sentry.io/privacy/",
    detail: "error and performance monitoring, only after monitoring consent.",
  } satisfies PrivacyServiceItem,
  contact: {
    heading: "ask for a change",
    body: "Contact is how to ask for deletion or a change to feedback or account data.",
  },
} as const;

/** Resume-only public surface: visitors browse the CV without accounts or tools. */
export const PRIVACY_PAGE_RESUME = {
  ...PRIVACY_PAGE,
  updatedDate: "23.12.2026",
  intro: "This portfolio is run by one operator. Visitors browse the public CV without an account.",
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
  ],
  serverRows: [
    {
      name: "rate limits",
      stored: "Client IP used as a Redis key to throttle abuse. Not a visitor profile.",
      kept: "short windows (minutes to hours)",
    },
  ],
  otherServices: [],
  contact: {
    heading: "ask for a change",
    body: "Contact is how to ask for deletion or a change to data described on this page.",
  },
} as const;
