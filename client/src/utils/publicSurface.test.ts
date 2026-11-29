import { describe, expect, it } from "vitest";

import { isResumeAllowedPath } from "@/utils/publicSurface";

describe("isResumeAllowedPath", () => {
  it("allows home and privacy only", () => {
    expect(isResumeAllowedPath("/")).toBe(true);
    expect(isResumeAllowedPath("/privacy")).toBe(true);
    expect(isResumeAllowedPath("/news")).toBe(false);
    expect(isResumeAllowedPath("/tools")).toBe(false);
    expect(isResumeAllowedPath("/login")).toBe(false);
  });
});
