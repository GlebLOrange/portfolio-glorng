import { beforeEach, describe, expect, it, vi } from "vitest";

import { restoreAuth } from "@/plugins/auth";

const mocks = vi.hoisted(() => ({
  isResumeSurface: false,
  sessionResolved: false,
  resolveSession: vi.fn<() => Promise<void>>(),
}));

vi.mock("@/utils/publicSurface", () => ({
  get isResumeSurface() {
    return mocks.isResumeSurface;
  },
  get isConstrainedSurface() {
    return mocks.isResumeSurface;
  },
}));

vi.mock("@/stores/auth", () => ({
  useAuthStore: () => ({
    get sessionResolved() {
      return mocks.sessionResolved;
    },
    resolveSession: mocks.resolveSession,
  }),
}));

describe("restoreAuth", () => {
  beforeEach(() => {
    mocks.isResumeSurface = false;
    mocks.sessionResolved = false;
    mocks.resolveSession.mockReset();
    mocks.resolveSession.mockResolvedValue();
  });

  it("skips session resolution on the resume-only surface", async () => {
    mocks.isResumeSurface = true;

    await restoreAuth();

    expect(mocks.resolveSession).not.toHaveBeenCalled();
  });

  it("resolves session on the full surface when unresolved", async () => {
    await restoreAuth();

    expect(mocks.resolveSession).toHaveBeenCalledTimes(1);
  });

  it("does not re-resolve when session is already resolved", async () => {
    mocks.sessionResolved = true;

    await restoreAuth();

    expect(mocks.resolveSession).not.toHaveBeenCalled();
  });
});
