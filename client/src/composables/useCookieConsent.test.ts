import type { App } from "vue";
import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
  acceptedCategory: vi.fn(),
  hide: vi.fn(),
  initFirebaseAnalytics: vi.fn(),
  initSentry: vi.fn(),
  disableSentry: vi.fn(),
  captureClientError: vi.fn(),
  run: vi.fn(),
  showPreferences: vi.fn(),
  router: { afterEach: vi.fn(), push: vi.fn() },
  firebaseEnabled: true,
  sentryEnabled: false,
}));

vi.mock("vanilla-cookieconsent", () => ({
  acceptedCategory: mocks.acceptedCategory,
  hide: mocks.hide,
  run: mocks.run,
  showPreferences: mocks.showPreferences,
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
  disableSentry: mocks.disableSentry,
  captureClientError: mocks.captureClientError,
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

  it("suppresses autoShow when Firebase and Sentry are off and opens preferences idempotently", async () => {
    mocks.firebaseEnabled = false;
    mocks.sentryEnabled = false;
    mocks.acceptedCategory.mockReturnValue(false);

    const { setupCookieConsent, showCookiePreferences } =
      await import("@/composables/useCookieConsent");
    const { cookieConsentState } = await import("@/composables/useCookieConsentState");
    setupCookieConsent({} as App);

    const config = mocks.run.mock.calls[0]?.[0];
    const description = config.language.translations.en.consentModal.description as string;

    expect(config.autoShow).toBe(false);
    expect(description.toLowerCase()).toContain("essential cookies only");
    expect(description.toLowerCase()).toContain("no optional categories");
    expect(cookieConsentState.value.initialized).toBe(true);
    expect(cookieConsentState.value.essential).toBe(true);

    showCookiePreferences();
    expect(mocks.run).toHaveBeenCalledTimes(1);
    expect(mocks.showPreferences).toHaveBeenCalledTimes(1);
  });

  it("clears sentryReplaySession from sessionStorage when monitoring consent is off", async () => {
    mocks.firebaseEnabled = false;
    mocks.sentryEnabled = true;
    mocks.acceptedCategory.mockReturnValue(false);

    const removeItem = vi.fn();
    vi.stubGlobal("sessionStorage", { removeItem });

    const { setupCookieConsent } = await import("@/composables/useCookieConsent");
    setupCookieConsent({} as App);

    const config = mocks.run.mock.calls[0]?.[0];
    expect(config.autoShow).toBe(true);
    config.onConsent();
    expect(removeItem).toHaveBeenCalledWith("sentryReplaySession");

    vi.unstubAllGlobals();
  });

  it("discloses _ga and _ga_* for about 2 years and auto-clears GA cookies", async () => {
    mocks.acceptedCategory.mockReturnValue(false);
    const { setupCookieConsent } = await import("@/composables/useCookieConsent");
    setupCookieConsent({} as App);

    const config = mocks.run.mock.calls[0]?.[0];
    const analyticsSection = config.language.translations.en.preferencesModal.sections.find(
      (section: { linkedCategory?: string }) => section.linkedCategory === "analytics",
    );
    const cookieNames = analyticsSection.cookieTable.body.map((row: { name: string }) => row.name);
    const cookieCopy = JSON.stringify(analyticsSection.cookieTable.body);

    expect(cookieNames).toEqual(["_ga", "_ga_*"]);
    expect(cookieCopy).toContain("about 2 years");
    expect(cookieCopy).not.toContain("_gid");
    expect(cookieCopy).not.toContain("24h");
    expect(config.categories.analytics.autoClear.cookies).toEqual([{ name: /^_ga/ }]);
  });

  it("logs a rejected analytics startup instead of leaving it unhandled", async () => {
    mocks.firebaseEnabled = true;
    mocks.acceptedCategory.mockReturnValue(true);
    mocks.initFirebaseAnalytics.mockRejectedValue(new Error("blocked"));

    const seen: unknown[] = [];
    const onReject = (event: PromiseRejectionEvent): void => {
      seen.push(event.reason);
      event.preventDefault();
    };
    window.addEventListener("unhandledrejection", onReject);

    const { setupCookieConsent } = await import("@/composables/useCookieConsent");
    setupCookieConsent({} as App);
    const config = mocks.run.mock.calls[0]?.[0];
    config.onConsent();

    await vi.waitFor(() => expect(mocks.initFirebaseAnalytics).toHaveBeenCalledOnce());
    await vi.waitFor(() =>
      expect(mocks.captureClientError).toHaveBeenCalledWith(expect.any(Error), {
        info: "firebase.init",
      }),
    );
    window.removeEventListener("unhandledrejection", onReject);
    expect(seen).toEqual([]);
  });
});
