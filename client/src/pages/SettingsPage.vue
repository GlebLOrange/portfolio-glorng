<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRouter } from "vue-router";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import LockIcon from "@/components/icons/LockIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import SettingsAccountSection from "@/components/settings/SettingsAccountSection.vue";
import SettingsPreferencesSection from "@/components/settings/SettingsPreferencesSection.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import CookieConsentStatus from "@/components/ui/CookieConsentStatus.vue";
import { useApiAction } from "@/composables/useApiAction";
import { openCookiePreferences } from "@/composables/useCookieConsentState";
import { useNotify } from "@/composables/useNotify";
import { usePermissions } from "@/composables/usePermissions";
import { useUserPreferences } from "@/composables/useUserPreferences";
import { useAuthStore } from "@/stores/auth";
import { passwordStrength } from "@/utils/passwordPolicy";
import { isManagedSurface } from "@/utils/publicSurface";

const auth = useAuthStore();
const router = useRouter();
const { toast } = useNotify();
const { permissions } = usePermissions();
const { displayCurrency, loadPreferences, saveDisplayCurrency } = useUserPreferences();

const displayName = ref("");
const timezone = ref("UTC");
const savedCurrency = ref(displayCurrency.value);
/** Local draft — committed to preferences only on save. */
const currency = ref(displayCurrency.value);
const newEmail = ref("");
const emailPassword = ref("");
const currentPassword = ref("");
const newPassword = ref("");
const newPasswordConfirm = ref("");
const { run: runProfile, loading: savingProfile } = useApiAction();
const { run: runEmail, loading: savingEmail } = useApiAction();
const { run: runPassword, loading: savingPassword } = useApiAction();

const passwordCheck = computed(() => passwordStrength(newPassword.value));
const profileDisplayName = computed(() => displayName.value.trim() || null);
const isNameUnchanged = computed(
  () => profileDisplayName.value === (auth.user?.display_name ?? null),
);
const isTimezoneUnchanged = computed(
  () => timezone.value.trim() === (auth.user?.timezone ?? "UTC"),
);
const isCurrencyUnchanged = computed(() => currency.value === savedCurrency.value);
const canSaveProfile = computed(
  () =>
    !!timezone.value.trim() &&
    (!isNameUnchanged.value || !isTimezoneUnchanged.value || !isCurrencyUnchanged.value) &&
    !savingProfile.value,
);
const isEmailUnchanged = computed(
  () => newEmail.value.trim().toLowerCase() === (auth.user?.email ?? "").toLowerCase(),
);
const isEmailValid = computed(() => /^[^\s@]+@[^\s@]+$/.test(newEmail.value.trim()));
const canSaveEmail = computed(
  () =>
    isEmailValid.value && !isEmailUnchanged.value && !!emailPassword.value && !savingEmail.value,
);
const passwordsMatch = computed(
  () => !!newPasswordConfirm.value && newPassword.value === newPasswordConfirm.value,
);
const newPasswordError = computed(() =>
  newPassword.value && !passwordCheck.value.valid ? passwordCheck.value.message : undefined,
);
const confirmPasswordError = computed(() =>
  newPasswordConfirm.value && !passwordsMatch.value ? "Passwords do not match" : undefined,
);
const canSavePassword = computed(
  () =>
    !!currentPassword.value &&
    passwordCheck.value.valid &&
    passwordsMatch.value &&
    !savingPassword.value,
);

function syncFormFromUser(): void {
  displayName.value = auth.user?.display_name ?? "";
  timezone.value = auth.user?.timezone ?? "UTC";
  newEmail.value = auth.user?.email ?? "";
}

function handleOpenCookiePreferences(): void {
  void openCookiePreferences();
}

function handleLogout(): void {
  auth.logout();
  toast("Signed out", "info");
  void router.push("/");
}

onMounted(async () => {
  syncFormFromUser();
  if (isManagedSurface) return;
  await loadPreferences();
  savedCurrency.value = displayCurrency.value;
  currency.value = displayCurrency.value;
});

async function saveProfile(): Promise<void> {
  if (!canSaveProfile.value) return;
  await runProfile(
    async () => {
      if (!isNameUnchanged.value || !isTimezoneUnchanged.value) {
        await auth.updateProfile({
          ...(!isNameUnchanged.value ? { display_name: profileDisplayName.value } : {}),
          ...(!isTimezoneUnchanged.value ? { timezone: timezone.value.trim() } : {}),
        });
      }
      if (!isCurrencyUnchanged.value) {
        await saveDisplayCurrency(currency.value);
        savedCurrency.value = currency.value;
      }
      return true;
    },
    {
      successMessage: "Profile updated",
      errorMessage: "Profile update failed",
    },
  );
}

async function saveEmail(): Promise<void> {
  if (!canSaveEmail.value) return;
  const ok = await runEmail(
    async () => {
      await auth.changeEmail(newEmail.value.trim(), emailPassword.value);
      return true;
    },
    {
      successMessage: "Email updated — verify your new address",
      errorMessage: "Email change failed",
    },
  );
  if (ok) emailPassword.value = "";
}

async function savePassword(): Promise<void> {
  if (!canSavePassword.value) return;
  const ok = await runPassword(
    async () => {
      await auth.changePassword(currentPassword.value, newPassword.value, newPasswordConfirm.value);
      return true;
    },
    {
      successMessage: "Password changed — sign in again",
      errorMessage: "Password change failed",
    },
  );
  if (ok) {
    currentPassword.value = "";
    newPassword.value = "";
    newPasswordConfirm.value = "";
    await router.push("/login");
  }
}
</script>

<template>
  <!-- Section ids (#profile, #account, #privacy) kept as deep-link targets. -->
  <PageShell
    title="settings"
    :breadcrumbs="[{ label: 'settings' }]"
    back-to="/"
    body-width="column"
  >
    <div class="page-tool-actions page-tool-actions-stack mx-auto w-full max-w-xl">
      <!-- Single-owner managed surface: password rotation + logout only. -->
      <div
        v-if="isManagedSurface"
        class="divide-y divide-surface-border overflow-hidden rounded-xl bg-surface-card"
      >
        <section id="account" class="p-5" aria-labelledby="managed-account-heading">
          <div class="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 id="managed-account-heading" class="text-sm font-semibold text-surface-light">
                account
              </h2>
              <p class="mt-0.5 text-xs text-surface-muted">
                {{ auth.user?.email ?? "" }}
              </p>
            </div>
            <span
              class="rounded-md bg-surface-grid px-2 py-0.5 font-data text-xs text-surface-muted"
            >
              single-owner auth
            </span>
          </div>

          <form class="flex flex-col gap-3" @submit.prevent="savePassword">
            <BaseInput
              v-model="currentPassword"
              type="password"
              name="current-password"
              autocomplete="current-password"
              label="current password"
              tip="your current password"
              required
            />
            <BaseInput
              v-model="newPassword"
              type="password"
              name="new-password"
              autocomplete="new-password"
              label="new password"
              tip="at least 8 characters"
              :error="newPasswordError"
              required
            />
            <BaseInput
              v-model="newPasswordConfirm"
              type="password"
              name="confirm-new-password"
              autocomplete="new-password"
              label="confirm new password"
              tip="retype new password"
              :error="confirmPasswordError"
              required
            />
            <div class="flex flex-wrap items-center justify-between gap-2 pt-1">
              <p class="text-xs text-surface-muted">
                Changing your password revokes all active sessions.
              </p>
              <BaseButton
                type="submit"
                :variant="canSavePassword ? 'primary' : 'secondary'"
                size="sm"
                :icon="false"
                :loading="savingPassword"
                :disabled="!canSavePassword"
              >
                <LockIcon class-name="size-4 shrink-0" />
                {{ savingPassword ? "saving…" : "change password" }}
              </BaseButton>
            </div>
          </form>
        </section>

        <section class="flex flex-wrap items-center justify-between gap-2 p-5">
          <div>
            <p class="text-sm font-medium text-surface-light">session</p>
            <p class="text-xs text-surface-muted">Sign out on this browser.</p>
          </div>
          <BaseButton
            type="button"
            variant="secondary"
            size="sm"
            :icon="false"
            class="text-status-error"
            @click="handleLogout"
          >
            <CloseIcon class-name="size-4 shrink-0" />
            sign out
          </BaseButton>
        </section>
      </div>

      <!-- Full local/dev settings surface -->
      <div v-else class="divide-y divide-surface-border overflow-hidden rounded-xl bg-surface-card">
        <section
          id="profile"
          class="scroll-mt-40 p-5 md:scroll-mt-44"
          aria-labelledby="settings-profile-heading"
        >
          <h2 id="settings-profile-heading" class="mb-3 text-sm font-semibold text-surface-light">
            profile
          </h2>
          <SettingsPreferencesSection
            v-model:display-name="displayName"
            v-model:timezone="timezone"
            v-model:display-currency="currency"
            :saving="savingProfile"
            :can-save="canSaveProfile"
            @save="saveProfile"
          />
        </section>

        <section
          id="account"
          class="scroll-mt-40 p-5 md:scroll-mt-44"
          aria-labelledby="settings-account-heading"
        >
          <h2 id="settings-account-heading" class="mb-3 text-sm font-semibold text-surface-light">
            account
          </h2>
          <SettingsAccountSection
            v-model:new-email="newEmail"
            v-model:email-password="emailPassword"
            v-model:current-password="currentPassword"
            v-model:new-password="newPassword"
            v-model:new-password-confirm="newPasswordConfirm"
            :current-email="auth.user?.email ?? ''"
            :permissions="permissions"
            :saving-email="savingEmail"
            :can-save-email="canSaveEmail"
            :saving-password="savingPassword"
            :can-save-password="canSavePassword"
            :new-password-error="newPasswordError"
            :confirm-password-error="confirmPasswordError"
            @save-email="saveEmail"
            @save-password="savePassword"
            @logout="handleLogout"
          />
        </section>
      </div>
    </div>

    <template #footer>
      <div class="mx-auto flex w-full max-w-xl flex-col pt-3">
        <section
          id="privacy"
          class="scroll-mt-40 md:scroll-mt-44"
          aria-labelledby="settings-privacy-heading"
        >
          <h2 id="settings-privacy-heading" class="sr-only">privacy</h2>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <CookieConsentStatus />
            <BaseButton
              type="button"
              variant="secondary"
              size="sm"
              :icon="false"
              class="ml-auto gap-1.5"
              @click="handleOpenCookiePreferences"
            >
              <EyeIcon class-name="size-3.5 shrink-0" />
              cookie preferences
            </BaseButton>
          </div>
        </section>
      </div>
    </template>
  </PageShell>
</template>
