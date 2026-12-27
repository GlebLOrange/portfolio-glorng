import { defineStore } from "pinia";
import { computed, ref } from "vue";

import { clearCachedApi } from "@/composables/useCachedApi";
import { isHttpStatus } from "@/types/api";
import type { UserPreferences, UserResponse } from "@/types";
import { tryRefreshSession } from "@/utils/authSession";

export interface UpdateProfilePayload {
  display_name?: string | null;
  timezone?: string;
}

/** ponytail: keep axios out of the App/NavBar import graph until a method runs */
async function getApi() {
  const { api } = await import("@/composables/useApi");
  return api;
}

export const useAuthStore = defineStore("auth", () => {
  const user = ref<UserResponse | null>(null);
  const sessionResolved = ref(false);
  const sessionError = ref<string | null>(null);

  const isAuthenticated = computed(() => !!user.value);

  let authEpoch = 0;
  let catalogClearEpoch = 0;
  let resolveInFlight: Promise<void> | null = null;

  function clearUser(): void {
    authEpoch += 1;
    resolveInFlight = null;
    user.value = null;
    sessionResolved.value = true;
    clearCachedApi();
    const myClearEpoch = ++catalogClearEpoch;
    // Platform catalog module imports axios + auth — load it only when clearing.
    void import("@/composables/usePlatformCatalog")
      .then(({ clearPlatformCatalog }) => {
        if (myClearEpoch === catalogClearEpoch) {
          clearPlatformCatalog();
        }
      })
      .catch(() => {
        // Catalog reset is best-effort; a failed chunk must not toast on logout.
      });
  }

  function logout(): void {
    clearUser();
    sessionError.value = null;
    sessionResolved.value = true;
    void getApi().then((api) => api.post("/auth/logout").catch(() => undefined));
  }

  async function login(email: string, password: string): Promise<void> {
    const api = await getApi();
    await api.post("/auth/login", {
      email,
      password,
    });
    authEpoch += 1;
    catalogClearEpoch += 1;
    resolveInFlight = null;
    await fetchUser(authEpoch);
  }

  async function fetchUser(expectedEpoch?: number): Promise<void> {
    const api = await getApi();
    const { data } = await api.get<UserResponse>("/auth/me");
    if (expectedEpoch !== undefined && expectedEpoch !== authEpoch) {
      return;
    }
    user.value = data;
    try {
      const { syncGuestWeatherLocations } = await import("@/composables/useWeatherLocations");
      await syncGuestWeatherLocations();
    } catch {
      // Guest weather sync failure must not invalidate an authenticated session.
    }
  }

  async function updateProfile(payload: UpdateProfilePayload): Promise<void> {
    const api = await getApi();
    const { data } = await api.patch<UserResponse>("/auth/me", payload);
    user.value = data;
  }

  async function changeEmail(email: string, currentPassword: string): Promise<void> {
    const api = await getApi();
    await api.patch("/auth/me/email", {
      email,
      current_password: currentPassword,
    });
    await fetchUser();
  }

  async function changePassword(
    currentPassword: string,
    newPassword: string,
    passwordConfirm: string,
  ): Promise<void> {
    const api = await getApi();
    await api.post("/auth/change-password", {
      current_password: currentPassword,
      new_password: newPassword,
      password_confirm: passwordConfirm,
    });
    // Server bumps session_version and clears auth cookies — drop client session immediately.
    clearUser();
  }

  async function fetchPreferences(): Promise<UserPreferences> {
    const api = await getApi();
    const { data } = await api.get<UserPreferences>("/auth/me/preferences");
    return data;
  }

  async function updatePreferences(
    preferences: Partial<UserPreferences>,
  ): Promise<UserPreferences> {
    const api = await getApi();
    const { data } = await api.patch<UserPreferences>("/auth/me/preferences", preferences);
    if (user.value) {
      user.value = {
        ...user.value,
        preferences: {
          ...user.value.preferences,
          ...data,
        },
      };
    }
    return data;
  }

  async function deleteAccount(currentPassword: string): Promise<void> {
    const api = await getApi();
    await api.delete("/auth/me", {
      data: {
        current_password: currentPassword,
        confirm: true,
      },
    });
    clearUser();
  }

  async function runResolveSession(epoch: number): Promise<void> {
    sessionResolved.value = false;
    sessionError.value = null;
    // Keep prior user until auth failure is confirmed (avoids bounce on network/5xx blips).

    try {
      try {
        await fetchUser(epoch);
      } catch (err) {
        if (epoch !== authEpoch) return;
        if (!isHttpStatus(err, 401)) {
          throw err;
        }
        if (!(await tryRefreshSession())) {
          if (epoch === authEpoch) clearUser();
          return;
        }
        if (epoch !== authEpoch) return;
        await fetchUser(epoch);
      }
    } catch (err) {
      if (epoch !== authEpoch) return;
      if (isHttpStatus(err, 401)) {
        clearUser();
        return;
      }
      sessionError.value =
        err instanceof Error && err.message ? err.message : "Unable to restore session";
      throw err;
    } finally {
      if (epoch === authEpoch) {
        sessionResolved.value = true;
      }
    }
  }

  /** Restore session from cookies; try refresh before treating user as logged out. */
  async function resolveSession(): Promise<void> {
    if (resolveInFlight) {
      return resolveInFlight;
    }
    const epoch = authEpoch;
    const current = runResolveSession(epoch).finally(() => {
      if (resolveInFlight === current) {
        resolveInFlight = null;
      }
    });
    resolveInFlight = current;
    return current;
  }

  return {
    user,
    sessionResolved,
    sessionError,
    isAuthenticated,
    clearUser,
    logout,
    login,
    fetchUser,
    updateProfile,
    changeEmail,
    changePassword,
    fetchPreferences,
    updatePreferences,
    deleteAccount,
    resolveSession,
  };
});
