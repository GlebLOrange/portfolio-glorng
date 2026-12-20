import { readonly, ref } from "vue";

export interface CookieConsentStatusState {
  initialized: boolean;
  essential: true;
  analytics: boolean;
  monitoring: boolean;
}

const state = ref<CookieConsentStatusState>({
  initialized: false,
  essential: true,
  analytics: false,
  monitoring: false,
});

export const cookieConsentState = readonly(state);

export function updateCookieConsentState(
  next: Partial<Omit<CookieConsentStatusState, "essential">>,
): void {
  state.value = {
    ...state.value,
    ...next,
    essential: true,
  };
}

/** Lazy-load cookie consent setup if needed and open the preferences modal. */
export async function openCookiePreferences(): Promise<void> {
  const { showCookiePreferences } = await import("@/composables/useCookieConsent");
  showCookiePreferences();
}
