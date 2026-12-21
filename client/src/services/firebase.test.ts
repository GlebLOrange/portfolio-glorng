import type { Router } from "vue-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  getAnalytics: vi.fn(),
  initializeAnalytics: vi.fn(() => ({ app: "analytics" })),
  initializeApp: vi.fn(() => ({ name: "app" })),
  logEvent: vi.fn(),
  setAnalyticsCollectionEnabled: vi.fn(),
}));

vi.mock("@/constants/firebase", () => ({
  isFirebaseAnalyticsEnabled: true,
  isFirebaseEnabled: true,
}));

vi.mock("firebase/app", () => ({
  initializeApp: mocks.initializeApp,
}));

vi.mock("firebase/analytics", () => ({
  getAnalytics: mocks.getAnalytics,
  initializeAnalytics: mocks.initializeAnalytics,
  logEvent: mocks.logEvent,
  setAnalyticsCollectionEnabled: mocks.setAnalyticsCollectionEnabled,
}));

function makeRouter(route: {
  fullPath: string;
  name?: string;
  meta?: Record<string, unknown>;
}): Router {
  return {
    currentRoute: { value: route },
    afterEach: vi.fn(() => vi.fn()),
  } as unknown as Router;
}

describe("initFirebaseAnalytics", () => {
  beforeEach(() => {
    vi.resetModules();
    vi.clearAllMocks();
    document.title = "";
    vi.unstubAllEnvs();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("initializes Analytics without an automatic first page_view and logs one manual event", async () => {
    const { initFirebaseAnalytics } = await import("@/services/firebase");
    const router = makeRouter({
      fullPath: "/",
      name: "home",
      meta: { title: "Python Backend / FastAPI Engineer" },
    });

    await initFirebaseAnalytics(router);

    expect(mocks.initializeAnalytics).toHaveBeenCalledWith(
      { name: "app" },
      { config: { send_page_view: false } },
    );
    expect(mocks.getAnalytics).not.toHaveBeenCalled();
    expect(mocks.logEvent).toHaveBeenCalledOnce();
    expect(mocks.logEvent).toHaveBeenCalledWith(
      { app: "analytics" },
      "page_view",
      expect.objectContaining({
        page_path: "/",
        page_title: "Python Backend / FastAPI Engineer",
      }),
    );
  });

  it("strips hashes from analytics page_path after scrubbing sensitive query keys", async () => {
    const { initFirebaseAnalytics } = await import("@/services/firebase");
    const router = makeRouter({
      fullPath: "/verify-email?token=abc#x",
      name: "verify-email",
      meta: { title: "Verify email" },
    });

    await initFirebaseAnalytics(router);

    expect(mocks.logEvent).toHaveBeenCalledWith(
      { app: "analytics" },
      "page_view",
      expect.objectContaining({
        page_path: "/verify-email",
        page_title: "Verify email",
      }),
    );
  });

  it("falls back page_title from document.title then the route name", async () => {
    const { initFirebaseAnalytics } = await import("@/services/firebase");

    document.title = "Document title";
    await initFirebaseAnalytics(
      makeRouter({ fullPath: "/tools", name: "tools", meta: { title: 12 } }),
    );
    expect(mocks.logEvent).toHaveBeenLastCalledWith(
      { app: "analytics" },
      "page_view",
      expect.objectContaining({ page_title: "Document title" }),
    );

    vi.resetModules();
    document.title = "";
    const { initFirebaseAnalytics: initAgain } = await import("@/services/firebase");
    await initAgain(makeRouter({ fullPath: "/tools", name: "tools", meta: {} }));
    expect(mocks.logEvent).toHaveBeenLastCalledWith(
      { app: "analytics" },
      "page_view",
      expect.objectContaining({ page_title: "tools" }),
    );
  });

  it("includes debug_mode on development page_view events", async () => {
    vi.stubEnv("MODE", "development");
    const { initFirebaseAnalytics } = await import("@/services/firebase");

    await initFirebaseAnalytics(
      makeRouter({ fullPath: "/", name: "home", meta: { title: "Home" } }),
    );

    expect(mocks.logEvent).toHaveBeenCalledWith(
      { app: "analytics" },
      "page_view",
      expect.objectContaining({ debug_mode: true }),
    );
  });
});
