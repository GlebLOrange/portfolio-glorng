<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import EyeIcon from "@/components/icons/EyeIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import SettingsAccountSection from "@/components/settings/SettingsAccountSection.vue";
import SettingsPreferencesSection from "@/components/settings/SettingsPreferencesSection.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import CookieConsentStatus from "@/components/ui/CookieConsentStatus.vue";
import { openCookiePreferences } from "@/composables/useCookieConsentState";
import { useUserPreferences } from "@/composables/useUserPreferences";
import { useApiAction } from "@/composables/useApiAction";
import { usePermissions } from "@/composables/usePermissions";
import { useAuthStore } from "@/stores/auth";
import { passwordStrength } from "@/utils/passwordPolicy";

const auth = useAuthStore();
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

onMounted(async () => {
  syncFormFromUser();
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
      successMessage: "Password changed",
      errorMessage: "Password change failed",
    },
  );
  if (ok) {
    currentPassword.value = "";
    newPassword.value = "";
    newPasswordConfirm.value = "";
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
      <div class="overflow-hidden rounded-xl border border-surface-border bg-surface-card">
        <section
          id="profile"
          class="scroll-mt-40 p-4 md:scroll-mt-44"
          aria-labelledby="settings-profile-heading"
        >
          <h2
            id="settings-profile-heading"
            class="mb-3 text-xs font-semibold tracking-[0.24em] text-tertiary"
          >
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
          class="scroll-mt-40 border-t border-surface-border p-4 md:scroll-mt-44"
          aria-labelledby="settings-account-heading"
        >
          <h2
            id="settings-account-heading"
            class="mb-3 text-xs font-semibold tracking-[0.24em] text-tertiary"
          >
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
