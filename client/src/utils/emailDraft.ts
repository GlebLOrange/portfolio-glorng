import { readStorageJson, removeStorageItem, writeStorageJson } from "@/utils/safeStorage";

/** sessionStorage key for Feedback → EmailTool draft handoff (not secrets; still cleared on consume). */
export const EMAIL_DRAFT_STORAGE_KEY = "glorng:email-draft";

export interface EmailDraft {
  to: string;
  subject: string;
  body: string;
}

export interface FeedbackReplySource {
  email: string;
  theme: string;
  message: string;
  author_name?: string;
  rating?: number | null;
}

/** Build a preloaded reply draft from a submitted visitor review or feedback item. */
export function buildFeedbackReplyDraft(item: FeedbackReplySource): EmailDraft {
  const author = item.author_name?.trim();
  const greeting = author ? `Hi ${author},` : "Hi,";
  const ratingLine = item.rating != null ? `Rating: ${item.rating}/5\n` : "";
  const subject = /^re:/i.test(item.theme.trim()) ? item.theme.trim() : `Re: ${item.theme.trim()}`;
  return {
    to: item.email,
    subject,
    body: `${greeting}\n\nThanks for your review!\n\n--- Original review ---\nTopic: ${item.theme}\n${ratingLine}${item.message}`,
  };
}

function isString(value: unknown): value is string {
  return typeof value === "string";
}

/** Validate and normalize a draft payload; returns null when shape is invalid. */
export function parseEmailDraft(raw: unknown): EmailDraft | null {
  if (!raw || typeof raw !== "object") {
    return null;
  }
  const record = raw as Record<string, unknown>;
  if (!isString(record.to) || !isString(record.subject) || !isString(record.body)) {
    return null;
  }
  return {
    to: record.to,
    subject: record.subject,
    body: record.body,
  };
}

/** Persist an email draft for the next EmailTool mount. */
export function writeEmailDraft(draft: EmailDraft): void {
  writeStorageJson("session", EMAIL_DRAFT_STORAGE_KEY, draft);
}

/**
 * Read and remove a stored email draft.
 * Returns null when missing or invalid.
 */
export function consumeEmailDraft(): EmailDraft | null {
  const parsed = readStorageJson("session", EMAIL_DRAFT_STORAGE_KEY);
  removeStorageItem("session", EMAIL_DRAFT_STORAGE_KEY);
  if (parsed === undefined) {
    return null;
  }
  return parseEmailDraft(parsed);
}
