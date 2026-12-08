import type { App } from "vue";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  acceptedCategory: vi.fn(),
  initFirebaseAnalytics: vi.fn(),
  initSentry: vi.fn(),
  run: vi.fn(),
  router: { afterEach: vi.fn() },
  firebaseEnabled: true,
  sentryEnabled: false,
}));

vi.mock("vanilla-cookieconsent", () => ({
  acceptedCategory: mocks.acceptedCategory,
  run: mocks.run,
}));

vi.mock("vanilla-cookieconsent/dist/cookieconsent.css", () => ({}));

vi.mock("@/constants/firebase", () => ({
  get isFirebaseAnalyticsEnabled() {
    return mocks.firebaseEnabled;
  },
}));

vi.mock("@/constants/sentry", () => ({
  get isSentryEnabled() {
    return mocks.sentryEnabled;
  },
}));

vi.mock("@/instrument", () => ({
  initSentry: mocks.initSentry,
}));

vi.mock("@/services/firebase", () => ({
  initFirebaseAnalytics: mocks.initFirebaseAnalytics,
}));

vi.mock("@/router", () => ({
  default: mocks.router,
}));

describe("setupCookieConsent", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.firebaseEnabled = true;
    mocks.sentryEnabled = false;
    vi.resetModules();
  });

  it("initializes Firebase Analytics only after analytics consent", async () => {
    const { setupCookieConsent } = await import("@/composables/useCookieConsent");
    const app = {} as App;

    mocks.acceptedCategory.mockReturnValue(false);
    setupCookieConsent(app);

    const config = mocks.run.mock.calls[0]?.[0];
    expect(config).toBeTruthy();
    config.onConsent();
    expect(mocks.initFirebaseAnalytics).not.toHaveBeenCalled();

    mocks.acceptedCategory.mockImplementation((category: string) => category === "analytics");
    config.onChange();

    // applyConsent loads firebase via dynamic import
    await vi.waitFor(() => expect(mocks.initFirebaseAnalytics).toHaveBeenCalledOnce());
    expect(mocks.initFirebaseAnalytics).toHaveBeenCalledWith(mocks.router);
  });

  it("uses essential-cookies-only modal copy when Firebase and Sentry are off", async () => {
    mocks.firebaseEnabled = false;
    mocks.sentryEnabled = false;

    const { setupCookieConsent } = await import("@/composables/useCookieConsent");
    setupCookieConsent({} as App);

    const config = mocks.run.mock.calls[0]?.[0];
    const description = config.language.translations.en.consentModal.description as string;

    expect(description.toLowerCase()).toContain("essential cookies only");
    expect(description.toLowerCase()).toContain("no optional categories");
    expect(description.toLowerCase()).not.toContain("you can choose which categories");
    expect(description.toLowerCase()).not.toContain("analytics");
    expect(description.toLowerCase()).not.toContain("monitoring");
  });
});
