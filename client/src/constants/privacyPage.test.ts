import { describe, expect, it } from "vitest";

import { PRIVACY_PAGE, PRIVACY_PAGE_RESUME } from "@/constants/privacyPage";

const REQUIRED_BROWSER_NAMES = ["access_token", "cc_cookie"] as const;
const REQUIRED_SECTION_HEADINGS = ["this browser", "this server", "other services"] as const;

describe("privacyPage fixture", () => {
  it("keeps the title, updated date, intro, highlights, and contact copy", () => {
    expect(PRIVACY_PAGE.title).toBe("privacy policy");
    expect(PRIVACY_PAGE.updatedDate).toBe("27.12.2026");
    expect(PRIVACY_PAGE.intro).toContain("This portfolio is run by one operator.");
    expect(PRIVACY_PAGE.highlights.length).toBe(3);
    expect(PRIVACY_PAGE.infrastructureServices.map((s) => s.id)).toEqual([
      "cloudflare",
      "hetzner",
      "sentry-server",
    ]);
    expect(PRIVACY_PAGE.contact.body).toBe(
      "Contact is how to ask for deletion or a change to feedback or account data.",
    );
  });

  it("fails if privacy tables omit access_token, cc_cookie, or the three section headings", () => {
    const browserNames = PRIVACY_PAGE.browserRows.map((row) => row.name);
    for (const name of REQUIRED_BROWSER_NAMES) {
      expect(browserNames).toContain(name);
    }

    const headings = [
      PRIVACY_PAGE.sections.browser,
      PRIVACY_PAGE.sections.server,
      PRIVACY_PAGE.sections.other,
    ];
    expect(headings).toEqual([...REQUIRED_SECTION_HEADINGS]);
  });

  it("keeps resume-surface copy free of accounts, tools, and donations", () => {
    const blob = JSON.stringify(PRIVACY_PAGE_RESUME).toLowerCase();
    expect(PRIVACY_PAGE_RESUME.updatedDate).toBe("27.12.2026");
    expect(PRIVACY_PAGE_RESUME.browserRows.map((row) => row.name)).toEqual(["cc_cookie", "theme"]);
    expect(PRIVACY_PAGE_RESUME.serverRows.map((row) => row.name)).toEqual([
      "rate limits",
      "server crash logs",
    ]);
    expect(PRIVACY_PAGE_RESUME.otherServices).toEqual([]);
    for (const banned of [
      "jwt",
      "access_token",
      "refresh_token",
      "feedback",
      "weather",
      "qr",
      "short link",
      "donation",
      "stripe",
    ]) {
      expect(blob).not.toContain(banned);
    }
  });
});
