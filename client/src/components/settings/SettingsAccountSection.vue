<script setup lang="ts">
import { computed } from "vue";

import BaseButton from "@/components/ui/BaseButton.vue";
import { Card, CardBody } from "@/components/ui/card";
import BaseInput from "@/components/ui/BaseInput.vue";
import { PLATFORM_SERVICES } from "@/platform/services";
import { formatPermissionLabel } from "@/utils/permissions";

const newEmail = defineModel<string>("newEmail", { required: true });
const emailPassword = defineModel<string>("emailPassword", { required: true });
const currentPassword = defineModel<string>("currentPassword", { required: true });
const newPassword = defineModel<string>("newPassword", { required: true });
const newPasswordConfirm = defineModel<string>("newPasswordConfirm", { required: true });

defineProps<{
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
}>();

const serviceNames = computed(() => {
  const map = new Map<string, string>();
  for (const service of PLATFORM_SERVICES) {
    map.set(service.slug, service.name);
  }
  return map;
});

function permissionTitle(permission: string): string {
  return permission;
}

function permissionDisplay(permission: string): string {
  return formatPermissionLabel(permission, serviceNames.value);
}
</script>

<template>
  <Card variant="compact">
    <CardBody>
      <div class="space-y-4">
        <form class="space-y-3" @submit.prevent="emit('saveEmail')">
          <BaseInput
            v-model="newEmail"
            type="email"
            name="email"
            autocomplete="email"
            label="new email"
            label-align="start"
            tip="email@example.com"
            required
          />
          <BaseInput
            v-model="emailPassword"
            type="password"
            name="current-password-for-email"
            autocomplete="current-password"
            label="current password"
            label-align="start"
            tip="confirm with your password"
            required
          />
          <div class="flex justify-end border-t border-surface-border/60 pt-3">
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

        <form
          class="space-y-3 border-t border-surface-border pt-4"
          @submit.prevent="emit('savePassword')"
        >
          <BaseInput
            v-model="currentPassword"
            type="password"
            name="current-password"
            autocomplete="current-password"
            label="current password"
            label-align="start"
            tip="your current password"
            required
          />
          <BaseInput
            v-model="newPassword"
            type="password"
            name="new-password"
            autocomplete="new-password"
            label="new password"
            label-align="start"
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
            label-align="start"
            tip="retype new password"
            :error="confirmPasswordError"
            required
          />
          <div
            class="flex flex-wrap items-center justify-between gap-2 border-t border-surface-border/60 pt-3"
          >
            <RouterLink
              to="/forgot-password"
              class="text-link inline-flex min-h-11 items-center rounded-lg px-1 text-sm"
            >
              forgot password?
            </RouterLink>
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
        </form>

        <div
          class="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 border-t border-surface-border pt-4"
        >
          <p class="text-xs text-surface-mid">permissions</p>
          <div v-if="permissions.length" class="flex flex-wrap gap-1.5 sm:justify-end">
            <span
              v-for="perm in permissions"
              :key="perm"
              class="break-words rounded-full border border-surface-border px-2 py-0.5 text-xs text-surface-light"
              :title="permissionTitle(perm)"
            >
              {{ permissionDisplay(perm) }}
            </span>
          </div>
          <p v-else class="text-xs text-surface-mid">No tool permissions — contact an admin.</p>
        </div>
      </div>
    </CardBody>
  </Card>
</template>
