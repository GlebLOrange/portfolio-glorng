import { describe, expect, it } from "vitest";

import { createLatestGuard } from "@/utils/latestGuard";

describe("createLatestGuard", () => {
  it("marks only the latest token as current", () => {
    const guard = createLatestGuard();
    const first = guard.next();
    expect(guard.isCurrent(first)).toBe(true);

    const second = guard.next();
    expect(guard.isCurrent(first)).toBe(false);
    expect(guard.isCurrent(second)).toBe(true);
  });

  it("invalidate() rejects all previously issued tokens", () => {
    const guard = createLatestGuard();
    const token = guard.next();
    expect(guard.isCurrent(token)).toBe(true);

    guard.invalidate();
    expect(guard.isCurrent(token)).toBe(false);
  });
});
