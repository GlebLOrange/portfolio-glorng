import { createPinia } from "pinia";
import { createApp } from "vue";

import App from "./App.vue";
import BaseImage from "@/components/ui/BaseImage.vue";
import { initColorTheme } from "@/composables/useColorTheme";
import { captureClientError } from "@/instrument";
import { restoreAuth } from "@/plugins/auth";
import { installGlobalErrorHandlers } from "@/utils/globalErrorHandlers";
import router from "./router";
import "./styles/main.css";

initColorTheme();

const app = createApp(App);

installGlobalErrorHandlers(app);

app.component("BaseImage", BaseImage);

const pinia = createPinia();
app.use(pinia);
app.use(router);

app.mount("#app");

void router.isReady().then(() => restoreAuth());

globalThis.setTimeout(() => {
  // Consent is optional. A blocked analytics chunk must not hit the crash toast.
  void import("./composables/useCookieConsent")
    .then(({ setupCookieConsent }) => {
      setupCookieConsent(app);
    })
    .catch((error: unknown) => {
      captureClientError(error, { info: "cookie_consent.load" });
    });
}, 0);
