import { describe, expect, it } from "vitest";

import {
  NOT_FOUND_DEFAULT,
  NOT_FOUND_PATH_CONTEXTS,
  NOT_FOUND_PATH_KEYS,
  NOT_FOUND_RECOVERY,
  notFoundContextForSegment,
} from "@/constants/notFoundPage";

const REQUIRED_PATH_KEYS = ["pricing", "rates", "terms", "tos", "signup", "register"] as const;

describe("notFoundPage fixture", () => {
  it("keeps default heading, helper copy, and recovery labels", () => {
    expect(NOT_FOUND_DEFAULT.heading).toBe("This path isn't on Gleb.Y.");
    expect(NOT_FOUND_DEFAULT.body).toBe("Check the URL or jump to a section below.");
    expect(NOT_FOUND_RECOVERY.home).toBe("Home");
    expect(NOT_FOUND_RECOVERY.goBack).toBe("Go back");
    expect(NOT_FOUND_RECOVERY.privacy).toBe("privacy");
    expect(NOT_FOUND_RECOVERY.experience).toBe("experience");
    expect(NOT_FOUND_RECOVERY.tools).toBe("tools");
    expect(NOT_FOUND_RECOVERY.news).toBe("news");
  });

  it("fails if a required 404 path key is missing", () => {
    for (const key of REQUIRED_PATH_KEYS) {
      expect(NOT_FOUND_PATH_KEYS).toContain(key);
      expect(NOT_FOUND_PATH_CONTEXTS[key]?.title).toBeTruthy();
      expect(NOT_FOUND_PATH_CONTEXTS[key]?.body).toBeTruthy();
    }
  });

  it("looks up warm copy by first path segment", () => {
    expect(notFoundContextForSegment("pricing")?.title).toBe(NOT_FOUND_PATH_CONTEXTS.pricing.title);
    expect(notFoundContextForSegment("terms")?.showPrivacy).toBe(true);
    expect(notFoundContextForSegment("unknown")).toBeNull();
  });
});
