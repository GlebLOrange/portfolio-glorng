<script setup lang="ts">
import { computed, ref, watch } from "vue";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import LockIcon from "@/components/icons/LockIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import { PLATFORM_SERVICES } from "@/platform/services";
import { formatPermissionLabel } from "@/utils/permissions";

const newEmail = defineModel<string>("newEmail", { required: true });
const emailPassword = defineModel<string>("emailPassword", { required: true });
const currentPassword = defineModel<string>("currentPassword", { required: true });
const newPassword = defineModel<string>("newPassword", { required: true });
const newPasswordConfirm = defineModel<string>("newPasswordConfirm", { required: true });

const props = defineProps<{
  currentEmail: string;
  permissions: string[];
  savingEmail: boolean;
  canSaveEmail: boolean;
  savingPassword: boolean;
  canSavePassword: boolean;
  /** Validation messages from the page (single source of truth). */
  newPasswordError?: string;
  confirmPasswordError?: string;
}>();

const emit = defineEmits<{
  saveEmail: [];
  savePassword: [];
  logout: [];
}>();

const editingEmail = ref(false);
const editingPassword = ref(false);
const emailSubmitPending = ref(false);
const passwordSubmitPending = ref(false);

const serviceNames = computed(() => {
  const map = new Map<string, string>();
  for (const service of PLATFORM_SERVICES) {
    map.set(service.slug, service.name);
  }
  return map;
});

function permissionDisplay(permission: string): string {
  return formatPermissionLabel(permission, serviceNames.value);
}

function startEmailEdit(): void {
  newEmail.value = props.currentEmail;
  emailPassword.value = "";
  editingEmail.value = true;
}

function cancelEmailEdit(): void {
  newEmail.value = props.currentEmail;
  emailPassword.value = "";
  emailSubmitPending.value = false;
  editingEmail.value = false;
}

function submitEmail(): void {
  emailSubmitPending.value = true;
  emit("saveEmail");
}

function startPasswordEdit(): void {
  currentPassword.value = "";
  newPassword.value = "";
  newPasswordConfirm.value = "";
  editingPassword.value = true;
}

function cancelPasswordEdit(): void {
  currentPassword.value = "";
  newPassword.value = "";
  newPasswordConfirm.value = "";
  passwordSubmitPending.value = false;
  editingPassword.value = false;
}

function submitPassword(): void {
  passwordSubmitPending.value = true;
  emit("savePassword");
}

watch(
  () => props.savingEmail,
  (saving) => {
    if (saving || !emailSubmitPending.value) return;
    emailSubmitPending.value = false;
    if (props.currentEmail.toLowerCase() === newEmail.value.trim().toLowerCase()) {
      emailPassword.value = "";
      editingEmail.value = false;
    }
  },
);

watch(
  [() => props.savingPassword, currentPassword, newPassword, newPasswordConfirm],
  ([saving]) => {
    // Parent clears password fields after `run()` resolves, which is after loading flips false.
    if (saving || !passwordSubmitPending.value) return;
    if (currentPassword.value || newPassword.value || newPasswordConfirm.value) return;
    passwordSubmitPending.value = false;
    editingPassword.value = false;
  },
);
</script>

<template>
  <div class="flex flex-col gap-3">
    <div v-if="!editingEmail" class="flex min-h-11 flex-wrap items-center justify-between gap-2">
      <div class="min-w-0">
        <p class="text-xs text-surface-muted">email</p>
        <p class="truncate text-sm text-surface-light">{{ currentEmail }}</p>
      </div>
      <BaseButton
        type="button"
        variant="secondary"
        size="sm"
        :icon="false"
        aria-label="change email"
        @click="startEmailEdit"
      >
        change
      </BaseButton>
    </div>
    <form v-else class="flex flex-col gap-2" @submit.prevent="submitEmail">
      <BaseInput
        v-model="newEmail"
        type="email"
        name="email"
        autocomplete="email"
        label="new email"
        tip="email@example.com"
        required
      />
      <BaseInput
        v-model="emailPassword"
        type="password"
        name="current-password-for-email"
        autocomplete="current-password"
        label="current password"
        tip="confirm with your password"
        required
      />
      <div class="flex flex-wrap items-center justify-end gap-2">
        <BaseButton
          type="button"
          variant="ghost"
          size="sm"
          :icon="false"
          :disabled="savingEmail"
          @click="cancelEmailEdit"
        >
          cancel
        </BaseButton>
        <BaseButton
          type="submit"
          :variant="canSaveEmail ? 'save' : 'secondary'"
          size="sm"
          :loading="savingEmail"
          :disabled="!canSaveEmail"
        >
          {{ savingEmail ? "saving…" : "change email" }}
        </BaseButton>
      </div>
    </form>

    <div
      v-if="!editingPassword"
      class="flex min-h-11 flex-wrap items-center justify-between gap-2 border-t border-surface-border pt-3"
    >
      <p class="text-sm text-surface-light">password</p>
      <div class="flex flex-wrap items-center gap-2">
        <RouterLink
          to="/forgot-password"
          class="text-link inline-flex min-h-11 items-center rounded-lg px-1 text-sm"
        >
          forgot password?
        </RouterLink>
        <BaseButton
          type="button"
          variant="secondary"
          size="sm"
          :icon="false"
          aria-label="change password"
          @click="startPasswordEdit"
        >
          <LockIcon class-name="size-3.5 shrink-0" />
          change
        </BaseButton>
      </div>
    </div>
    <form
      v-else
      class="flex flex-col gap-2 border-t border-surface-border pt-3"
      @submit.prevent="submitPassword"
    >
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
      <div class="flex flex-wrap items-center justify-between gap-2">
        <RouterLink
          to="/forgot-password"
          class="text-link inline-flex min-h-11 items-center rounded-lg px-1 text-sm"
        >
          forgot password?
        </RouterLink>
        <div class="flex flex-wrap items-center gap-2">
          <BaseButton
            type="button"
            variant="ghost"
            size="sm"
            :icon="false"
            :disabled="savingPassword"
            @click="cancelPasswordEdit"
          >
            cancel
          </BaseButton>
          <BaseButton
            type="submit"
            :variant="canSavePassword ? 'save' : 'secondary'"
            size="sm"
            :loading="savingPassword"
            :disabled="!canSavePassword"
          >
            {{ savingPassword ? "saving…" : "change password" }}
          </BaseButton>
        </div>
      </div>
    </form>

    <div
      class="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 border-t border-surface-border pt-3"
    >
      <p class="text-xs text-surface-mid">permissions</p>
      <div v-if="permissions.length" class="flex flex-wrap gap-1.5 sm:justify-end">
        <span
          v-for="perm in permissions"
          :key="perm"
          class="break-words rounded-full border border-surface-border px-2 py-0.5 text-xs text-surface-light"
          :title="perm"
        >
          {{ permissionDisplay(perm) }}
        </span>
      </div>
      <p v-else class="text-xs text-surface-mid">No tool permissions — contact an admin.</p>
    </div>

    <div
      class="flex min-h-11 flex-wrap items-center justify-between gap-2 border-t border-surface-border pt-3"
    >
      <p class="text-sm text-surface-light">session</p>
      <BaseButton
        type="button"
        variant="secondary"
        size="sm"
        :icon="false"
        class="text-status-error"
        @click="emit('logout')"
      >
        <CloseIcon class-name="size-3.5 shrink-0" />
        sign out
      </BaseButton>
    </div>
  </div>
</template>
