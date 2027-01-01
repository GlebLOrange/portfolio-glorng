import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  displayBreadcrumbLabel,
  formatBreadcrumbLabel,
  formatDate,
  formatEmbeddedDates,
  formatRelativeTime,
  formatScheduleDate,
  truncateBreadcrumbSlug,
} from "@/utils/format";

describe("formatBreadcrumbLabel", () => {
  it("keeps multi-word titles as a lowercase phrase", () => {
    expect(formatBreadcrumbLabel("app logs")).toBe("app logs");
    expect(formatBreadcrumbLabel("news sources")).toBe("news sources");
    expect(formatBreadcrumbLabel("edit news article")).toBe("edit news article");
    expect(formatBreadcrumbLabel("password generator")).toBe("password generator");
  });

  it("keeps kebab-case labels intact for article slugs", () => {
    expect(formatBreadcrumbLabel("url-shortener")).toBe("url-shortener");
    expect(formatBreadcrumbLabel("my-news-article")).toBe("my-news-article");
  });

  it("strips an existing section mark before normalizing", () => {
    expect(formatBreadcrumbLabel("§ tools")).toBe("tools");
    expect(formatBreadcrumbLabel("§expenses")).toBe("expenses");
  });

  it("preserves path-shaped labels for news edit crumbs", () => {
    expect(formatBreadcrumbLabel("news/my-slug")).toBe("news/my-slug");
    expect(displayBreadcrumbLabel("news/my-slug")).toBe("news/my-slug");
  });
});

describe("truncateBreadcrumbSlug", () => {
  it("returns short slugs unchanged", () => {
    expect(truncateBreadcrumbSlug("hello-world")).toBe("hello-world");
  });

  it("truncates long slugs to 14 characters with an ellipsis", () => {
    expect(truncateBreadcrumbSlug("this-is-a-very-long-news-slug")).toBe("this-is-a-very…");
    expect(truncateBreadcrumbSlug("this-is-a-very-long-news-slug").length).toBe(15);
  });
});

describe("displayBreadcrumbLabel", () => {
  it("aliases formatBreadcrumbLabel without a § prefix", () => {
    expect(displayBreadcrumbLabel("calculator")).toBe("calculator");
    expect(displayBreadcrumbLabel("app logs")).toBe("app logs");
    expect(displayBreadcrumbLabel("§ tools")).toBe("tools");
  });
});

describe("formatDate", () => {
  it("formats a calendar date as DD.MM.YYYY", () => {
    expect(formatDate("2000-02-22")).toBe("22.02.2000");
  });

  it("formats timestamps as DD.MM.YYYY, h:mm AM/PM", () => {
    expect(formatDate("2000-02-22T15:30:00")).toBe("22.02.2000, 3:30 PM");
    expect(formatDate("2000-02-22T00:05:00")).toBe("22.02.2000, 12:05 AM");
  });
});

describe("formatEmbeddedDates", () => {
  it("formats ISO timestamps inside free text", () => {
    const formatted = formatEmbeddedDates("Published: 2026-09-23T17:45:00+00:00.");
    expect(formatted).toMatch(/^Published: /);
    expect(formatted).toMatch(/\d{2}\.09\.2026, \d{1,2}:45 (AM|PM)/);
    expect(formatted).not.toContain("T17:45");
    expect(formatted).not.toMatch(/\d{4}-\d{2}-\d{2}T/);
  });

  it("leaves text without dates unchanged", () => {
    expect(formatEmbeddedDates("Reported by DW.")).toBe("Reported by DW.");
  });
});

describe("formatScheduleDate", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2025-06-07T12:00:00"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("returns Today for same calendar day", () => {
    const result = formatScheduleDate("2025-06-07T15:30:00");
    expect(result.headline).toBe("Today at 3:30 PM");
    expect(result.detail).toBe("07.06.2025, 3:30 PM");
  });

  it("returns Tomorrow for next calendar day", () => {
    const result = formatScheduleDate("2025-06-08T09:00:00");
    expect(result.headline).toBe("Tomorrow at 9:00 AM");
    expect(result.detail).toBe("08.06.2025, 9:00 AM");
  });

  it("returns Yesterday for previous calendar day", () => {
    const result = formatScheduleDate("2025-06-06T18:00:00");
    expect(result.headline).toBe("Yesterday at 6:00 PM");
    expect(result.detail).toBe("06.06.2025, 6:00 PM");
  });

  it("returns Today at time for near future same day", () => {
    const result = formatScheduleDate("2025-06-07T13:00:00");
    expect(result.headline).toBe("Today at 1:00 PM");
  });

  it("returns N days ago for recent past", () => {
    const result = formatScheduleDate("2025-06-05T12:00:00");
    expect(result.headline).toBe("2 days ago");
  });
});

describe("formatRelativeTime", () => {
  beforeEach(() => {
    vi.useFakeTimers();
    vi.setSystemTime(new Date("2025-06-07T12:00:00"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("returns just now for recent timestamps", () => {
    expect(formatRelativeTime("2025-06-07T11:59:30")).toBe("just now");
  });

  it("returns minutes ago", () => {
    expect(formatRelativeTime("2025-06-07T11:45:00")).toBe("15 minutes ago");
  });

  it("returns hours ago", () => {
    expect(formatRelativeTime("2025-06-07T09:00:00")).toBe("3 hours ago");
  });

  it("returns days ago", () => {
    expect(formatRelativeTime("2025-06-05T12:00:00")).toBe("2 days ago");
  });
});
