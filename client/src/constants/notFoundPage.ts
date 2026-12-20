/** Warm 404 copy for the catch-all page, including intentional public-surface gaps. */

export type NotFoundPathContext = {
  title: string;
  body: string;
  /** Extra recovery link when privacy is the natural next step. */
  showPrivacy?: boolean;
};

export const NOT_FOUND_PATH_KEYS = [
  "pricing",
  "rates",
  "terms",
  "tos",
  "signup",
  "register",
] as const;

export type NotFoundPathKey = (typeof NOT_FOUND_PATH_KEYS)[number];

export const NOT_FOUND_DEFAULT = {
  heading: "This path isn't on Gleb.Y.",
  body: "Check the URL or jump to a section below.",
} as const;

export const NOT_FOUND_RECOVERY = {
  home: "Home",
  goBack: "Go back",
  privacy: "privacy",
  experience: "experience",
  tools: "tools",
  news: "news",
} as const;

export const NOT_FOUND_PATH_CONTEXTS: Readonly<Record<NotFoundPathKey, NotFoundPathContext>> = {
  pricing: {
    title: "No public price list here.",
    body: "Compensation is role- and contract-specific. If you'd like to talk about work, send an inquiry from the home page.",
  },
  rates: {
    title: "No public price list here.",
    body: "Compensation is role- and contract-specific. If you'd like to talk about work, send an inquiry from the home page.",
  },
  terms: {
    title: "No public terms page.",
    body: "This is a personal portfolio, not a packaged product. Privacy details live on the privacy page.",
    showPrivacy: true,
  },
  tos: {
    title: "No public terms page.",
    body: "This is a personal portfolio, not a packaged product. Privacy details live on the privacy page.",
    showPrivacy: true,
  },
  signup: {
    title: "Signup isn't open.",
    body: "Accounts are owner-provisioned — there's no public registration on Gleb.Y.",
  },
  register: {
    title: "Signup isn't open.",
    body: "Accounts are owner-provisioned — there's no public registration on Gleb.Y.",
  },
};

/** Lookup warm copy for a first-path-segment key, or null for the default 404. */
export function notFoundContextForSegment(segment: string): NotFoundPathContext | null {
  switch (segment) {
    case "pricing":
    case "rates":
    case "terms":
    case "tos":
    case "signup":
    case "register":
      return NOT_FOUND_PATH_CONTEXTS[segment];
    default:
      return null;
  }
}
