import { effectScope, getCurrentScope, onScopeDispose, ref, watch, type EffectScope } from "vue";

import { api } from "@/composables/useApi";
import { useAuthStore } from "@/stores/auth";
import { isConstrainedSurface } from "@/utils/publicSurface";
import { readStorageString, writeStorageString } from "@/utils/safeStorage";

export const DISPLAY_CURRENCIES = ["PLN", "EUR", "USD", "BYN"] as const;
export type CurrencyCode = (typeof DISPLAY_CURRENCIES)[number];
const DEFAULT_DISPLAY_CURRENCY: CurrencyCode = "PLN";
const DISPLAY_CURRENCY_STORAGE_KEY = "glorng.displayCurrency";

function isCurrencyCode(value: string | null | undefined): value is CurrencyCode {
  return Boolean(value && (DISPLAY_CURRENCIES as readonly string[]).includes(value));
}

export interface UserPreferences {
  display_currency: string | null;
}

const preferencesLoaded = ref(false);
let authWatchScope: EffectScope | null = null;
let activeAuthStore: ReturnType<typeof useAuthStore> | null = null;
let activeWatchers = 0;

function readLocalCurrency(): CurrencyCode {
  const stored = readStorageString("local", DISPLAY_CURRENCY_STORAGE_KEY)?.trim().toUpperCase();
  if (isCurrencyCode(stored)) {
    return stored;
  }
  return DEFAULT_DISPLAY_CURRENCY;
}

export function useUserPreferences() {
  const auth = useAuthStore();
  const displayCurrency = ref<CurrencyCode>(readLocalCurrency());
  const loading = ref(false);

  async function loadPreferences(): Promise<void> {
    if (preferencesLoaded.value) {
      return;
    }
    if (!auth.isAuthenticated || isConstrainedSurface) {
      displayCurrency.value = readLocalCurrency();
      preferencesLoaded.value = true;
      return;
    }

    loading.value = true;
    try {
      const { data } = await api.get<UserPreferences>("/auth/me/preferences");
      if (isCurrencyCode(data.display_currency)) {
        displayCurrency.value = data.display_currency;
        writeStorageString("local", DISPLAY_CURRENCY_STORAGE_KEY, data.display_currency);
      } else {
        const local = readLocalCurrency();
        displayCurrency.value = local;
        await api.patch("/auth/me/preferences", { display_currency: local });
      }
    } catch {
      displayCurrency.value = readLocalCurrency();
    } finally {
      loading.value = false;
      preferencesLoaded.value = true;
    }
  }

  async function saveDisplayCurrency(currency: CurrencyCode): Promise<void> {
    const previous = displayCurrency.value;
    displayCurrency.value = currency;
    writeStorageString("local", DISPLAY_CURRENCY_STORAGE_KEY, currency);
    if (!auth.isAuthenticated || isConstrainedSurface) {
      return;
    }
    try {
      await api.patch("/auth/me/preferences", { display_currency: currency });
    } catch (err) {
      displayCurrency.value = previous;
      writeStorageString("local", DISPLAY_CURRENCY_STORAGE_KEY, previous);
      throw err;
    }
  }

  if (!authWatchScope || activeAuthStore !== auth) {
    authWatchScope?.stop();
    activeAuthStore = auth;
    authWatchScope = effectScope(true);
    authWatchScope.run(() => {
      watch(
        () => auth.isAuthenticated,
        () => {
          preferencesLoaded.value = false;
          void loadPreferences();
        },
      );
    });
  }
  if (getCurrentScope()) {
    activeWatchers += 1;
    onScopeDispose(() => {
      activeWatchers = Math.max(0, activeWatchers - 1);
      if (activeWatchers === 0) {
        authWatchScope?.stop();
        authWatchScope = null;
        activeAuthStore = null;
      }
    });
  }

  return {
    displayCurrency,
    loading,
    preferencesLoaded,
    loadPreferences,
    saveDisplayCurrency,
  };
}
