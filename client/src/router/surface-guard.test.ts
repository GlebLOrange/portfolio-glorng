import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("@/composables/useRouteSeo", () => ({
  applyRouteSeo: vi.fn(),
}));

describe("surface router guards", () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.resetModules();
  });

  it("redirects blocked routes to not-found once without looping on resume surface", async () => {
    vi.stubEnv("VITE_PUBLIC_SURFACE", "resume");
    const { default: router } = await import("@/router/index");

    await router.push("/tools#live-systems");
    await router.isReady();

    expect(router.currentRoute.value.name).toBe("not-found");
    expect(router.currentRoute.value.path).toBe("/tools");
    expect(router.currentRoute.value.hash).toBe("#live-systems");

    await router.push("/");
    expect(router.currentRoute.value.name).toBe("portfolio");
  });

  it("redirects disabled routes to not-found once without looping on managed surface", async () => {
    vi.stubEnv("VITE_PUBLIC_SURFACE", "managed");
    vi.doMock("@/composables/usePortfolioTools", () => ({
      usePortfolioTools: () => ({
        load: vi.fn().mockResolvedValue(undefined),
        hasEnabledTools: { value: false },
        isToolEnabled: () => false,
      }),
    }));

    const { default: router } = await import("@/router/index");

    await router.push("/tools#live-systems");
    await router.isReady();

    expect(router.currentRoute.value.name).toBe("not-found");
    expect(router.currentRoute.value.path).toBe("/tools");
  });
});
