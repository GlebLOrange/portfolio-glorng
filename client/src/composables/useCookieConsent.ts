import type { App } from "vue";
import * as CookieConsent from "vanilla-cookieconsent";
import "vanilla-cookieconsent/dist/cookieconsent.css";
import "@/styles/cookieconsent-theme.css";

import { updateCookieConsentState } from "@/composables/useCookieConsentState";
import { isFirebaseAnalyticsEnabled } from "@/constants/firebase";
import { isSentryEnabled } from "@/constants/sentry";
import { captureClientError } from "@/instrument";
import router from "@/router";
import { isResumeSurface } from "@/utils/publicSurface";

let hasLoadedFirebaseAnalytics = false;
let hasLoadedSentry = false;
let isInitialized = false;
let registeredApp: App | null = null;
let hasPrivacyClickListener = false;

function isViteDev(): boolean {
  return import.meta.env.MODE === "development";
}

function clearSentryReplaySession(): void {
  try {
    globalThis.sessionStorage?.removeItem("sentryReplaySession");
  } catch {
    // Ignore storage access errors in restricted environments.
  }
}

function syncConsentState(): void {
  const analyticsAccepted =
    isFirebaseAnalyticsEnabled && (isViteDev() || CookieConsent.acceptedCategory("analytics"));
  const monitoringAccepted = isSentryEnabled && CookieConsent.acceptedCategory("monitoring");
  updateCookieConsentState({
    initialized: true,
    analytics: analyticsAccepted,
    monitoring: monitoringAccepted,
  });
}

function installPrivacyLinkInterceptor(): void {
  if (hasPrivacyClickListener || typeof document === "undefined") return;
  hasPrivacyClickListener = true;
  document.addEventListener("click", (event) => {
    const target = event.target;
    if (!(target instanceof Element)) return;
    const link = target.closest('#cc-main a[href="/privacy"]');
    if (!link) return;
    event.preventDefault();
    CookieConsent.hide();
    void router.push("/privacy");
  });
}

function applyConsent(app: App | null): void {
  syncConsentState();

  if (isSentryEnabled) {
    if (CookieConsent.acceptedCategory("monitoring")) {
      if (app) {
        hasLoadedSentry = true;
        void import("@/instrument")
          .then(({ initSentry }) => initSentry(app))
          .catch((error: unknown) => {
            captureClientError(error, { info: "sentry.init" });
          });
      }
    } else {
      clearSentryReplaySession();
      if (hasLoadedSentry) {
        void import("@/instrument")
          .then(({ disableSentry }) => disableSentry())
          .catch((error: unknown) => {
            captureClientError(error, { info: "sentry.disable" });
          });
      }
    }
  }

  if (isFirebaseAnalyticsEnabled) {
    // ponytail: Vite `development` skips the consent gate so localhost hits reach GA.
    if (isViteDev() || CookieConsent.acceptedCategory("analytics")) {
      hasLoadedFirebaseAnalytics = true;
      void import("@/services/firebase")
        .then(({ initFirebaseAnalytics }) => initFirebaseAnalytics(router))
        .catch((error: unknown) => {
          captureClientError(error, { info: "firebase.init" });
        });
    } else if (hasLoadedFirebaseAnalytics) {
      void import("@/services/firebase")
        .then(({ disableFirebaseAnalytics }) => disableFirebaseAnalytics())
        .catch((error: unknown) => {
          captureClientError(error, { info: "firebase.disable" });
        });
    }
  }
}

export function setupCookieConsent(app?: App): void {
  if (app) {
    registeredApp = app;
  }
  if (isInitialized) return;
  isInitialized = true;

  installPrivacyLinkInterceptor();

  const hasOptionalCategories = isFirebaseAnalyticsEnabled || isSentryEnabled;
  const cookieDomain =
    typeof window !== "undefined" && window.location.hostname
      ? window.location.hostname
      : "first-party";

  const categories: CookieConsent.CookieConsentConfig["categories"] = {
    necessary: {
      enabled: true,
      readOnly: true,
    },
  };

  if (isSentryEnabled) {
    categories.monitoring = {
      autoClear: {
        cookies: [{ name: /^sentry/ }],
      },
    };
  }

  if (isFirebaseAnalyticsEnabled) {
    categories.analytics = {
      autoClear: {
        cookies: [{ name: /^_ga/ }],
      },
    };
  }

  const preferenceSections = [
    {
      title: "Strictly necessary",
      description: isResumeSurface
        ? "These cookies are essential for the site to function (storing your cookie preferences)."
        : "These cookies are essential for the site to function (authentication, session management, and cookie preferences).",
      linkedCategory: "necessary",
    },
    ...(isFirebaseAnalyticsEnabled
      ? [
          {
            title: "Analytics",
            description:
              "Firebase Analytics helps us understand how visitors interact with the site.",
            linkedCategory: "analytics",
            cookieTable: {
              headers: {
                name: "Name",
                domain: "Domain",
                description: "Description",
              },
              body: [
                {
                  name: "_ga",
                  domain: cookieDomain,
                  description: "Distinguishes unique users for Firebase Analytics.",
                },
                {
                  name: "_ga_*",
                  domain: cookieDomain,
                  description: "Stores Firebase Analytics session state (about 2 years).",
                },
              ],
            },
          },
        ]
      : []),
    ...(isSentryEnabled
      ? [
          {
            title: "Error monitoring",
            description:
              "Sentry captures errors and performance data to help us fix issues faster (uses sessionStorage for replay state).",
            linkedCategory: "monitoring",
          },
        ]
      : []),
  ];

  CookieConsent.run({
    autoShow: hasOptionalCategories,

    guiOptions: {
      consentModal: {
        layout: "box inline",
        position: "bottom right",
        equalWeightButtons: false,
      },
      preferencesModal: {
        layout: "box",
      },
    },

    categories,

    onConsent: () => applyConsent(registeredApp),
    onChange: () => applyConsent(registeredApp),

    language: {
      default: "en",
      translations: {
        en: {
          consentModal: {
            label: "Cookie preferences",
            description:
              isFirebaseAnalyticsEnabled && isSentryEnabled
                ? "This site uses cookies for analytics and error monitoring to improve your experience. You can choose which categories to allow."
                : isFirebaseAnalyticsEnabled
                  ? "This site uses cookies for analytics to improve your experience. You can choose which categories to allow."
                  : isSentryEnabled
                    ? "This site uses cookies for error monitoring to improve your experience. You can choose which categories to allow."
                    : "This site uses essential cookies only. There are no optional categories to choose.",
            acceptAllBtn: "accept all",
            acceptNecessaryBtn: "reject all",
            showPreferencesBtn: "manage preferences",
            footer: '<a href="/privacy">Privacy Policy</a>',
          },
          preferencesModal: {
            title: "Cookie preferences",
            acceptAllBtn: "accept all",
            acceptNecessaryBtn: "reject all",
            savePreferencesBtn: "save preferences",
            closeIconLabel: "close",
            sections: preferenceSections,
          },
        },
      },
    },
  });

  syncConsentState();
  if (isViteDev()) applyConsent(registeredApp);
}

export function showCookiePreferences(): void {
  if (!isInitialized) {
    setupCookieConsent();
  }
  CookieConsent.showPreferences();
}
