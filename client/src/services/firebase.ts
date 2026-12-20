import type { FirebaseApp } from "firebase/app";
import type { Analytics } from "firebase/analytics";
import type { RouteLocationNormalized, Router } from "vue-router";

import { isFirebaseAnalyticsEnabled, isFirebaseEnabled } from "@/constants/firebase";
import { scrubSensitivePath } from "@/utils/sensitiveUrl";

let app: FirebaseApp | null = null;
let analytics: Analytics | null = null;
let removeAnalyticsRouteHook: (() => void) | null = null;

/** Analytics page_path: scrubbed path without the hash fragment. */
function analyticsPagePath(fullPath: string): string {
  return scrubSensitivePath(fullPath).split("#", 1)[0] ?? "";
}

function analyticsPageTitle(route: RouteLocationNormalized): string | undefined {
  if (typeof route.meta.title === "string") return route.meta.title;
  if (document.title) return document.title;
  return route.name?.toString();
}

function firebaseConfig() {
  return {
    apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
    authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
    projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
    appId: import.meta.env.VITE_FIREBASE_APP_ID,
    measurementId: import.meta.env.VITE_FIREBASE_MEASUREMENT_ID,
  };
}

async function getFirebaseApp(): Promise<FirebaseApp> {
  if (!isFirebaseEnabled) {
    throw new Error("Firebase is not configured");
  }
  const { initializeApp } = await import("firebase/app");
  app ??= initializeApp(firebaseConfig());
  return app;
}

let analyticsEpoch = 0;

export async function initFirebaseAnalytics(router: Router): Promise<void> {
  if (!isFirebaseAnalyticsEnabled) return;
  const epoch = ++analyticsEpoch;

  const { initializeAnalytics, logEvent, setAnalyticsCollectionEnabled } =
    await import("firebase/analytics");
  if (epoch !== analyticsEpoch) return;
  const firebaseApp = await getFirebaseApp();
  if (epoch !== analyticsEpoch) return;
  analytics ??= initializeAnalytics(firebaseApp, {
    config: { send_page_view: false },
  });
  setAnalyticsCollectionEnabled(analytics, true);

  if (removeAnalyticsRouteHook) return;

  const debugMode = import.meta.env.MODE === "development";
  const emitPageView = (route: RouteLocationNormalized): void => {
    if (!analytics) return;
    logEvent(analytics, "page_view", {
      page_path: analyticsPagePath(route.fullPath),
      page_title: analyticsPageTitle(route),
      ...(debugMode ? { debug_mode: true } : {}),
    });
  };

  emitPageView(router.currentRoute.value);
  removeAnalyticsRouteHook = router.afterEach((to) => {
    emitPageView(to);
  });
}

export async function disableFirebaseAnalytics(): Promise<void> {
  analyticsEpoch += 1;
  removeAnalyticsRouteHook?.();
  removeAnalyticsRouteHook = null;
  if (!analytics) return;

  const { setAnalyticsCollectionEnabled } = await import("firebase/analytics");
  if (analytics) {
    setAnalyticsCollectionEnabled(analytics, false);
  }
}
