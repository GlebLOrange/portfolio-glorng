import { describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  app: {
    component: vi.fn(),
    mount: vi.fn(),
    use: vi.fn(),
    config: { errorHandler: undefined as unknown },
  },
  router: {
    isReady: vi.fn(() => Promise.resolve()),
  },
  restoreAuth: vi.fn(),
  installGlobalErrorHandlers: vi.fn(),
  setupCookieConsent: vi.fn(),
  captureClientError: vi.fn(),
}));

vi.mock("vue", async (importActual) => {
  const actual = await importActual<typeof import("vue")>();
  return {
    ...actual,
    createApp: vi.fn(() => mocks.app),
  };
});

vi.mock("@/plugins/auth", () => ({
  restoreAuth: mocks.restoreAuth,
}));

vi.mock("@/utils/globalErrorHandlers", () => ({
  installGlobalErrorHandlers: mocks.installGlobalErrorHandlers,
}));

vi.mock("./router", () => ({
  default: mocks.router,
}));

vi.mock("@/composables/useCookieConsent", () => ({
  setupCookieConsent: mocks.setupCookieConsent,
}));

vi.mock("@/instrument", () => ({
  captureClientError: mocks.captureClientError,
}));

describe("main", () => {
  it("starts auth restoration after mounting the app", async () => {
    await import("@/main");
    await mocks.router.isReady.mock.results[0]?.value;

    expect(mocks.installGlobalErrorHandlers).toHaveBeenCalledWith(mocks.app);
    expect(mocks.app.mount).toHaveBeenCalledWith("#app");
    expect(mocks.restoreAuth).toHaveBeenCalledOnce();
  });

  it("logs a cookie-consent startup failure", async () => {
    vi.resetModules();
    mocks.setupCookieConsent.mockImplementation(() => {
      throw new Error("blocked");
    });
    vi.useFakeTimers();
    await import("@/main");
    await vi.runAllTimersAsync();
    expect(mocks.captureClientError).toHaveBeenCalledWith(expect.any(Error), {
      info: "cookie_consent.load",
    });
    vi.useRealTimers();
  });
});
