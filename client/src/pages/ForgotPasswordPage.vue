<script setup lang="ts">
import { computed, ref, useTemplateRef } from "vue";

import AuthPageShell from "@/components/auth/AuthPageShell.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import { api } from "@/composables/useApi";
import { useNotify } from "@/composables/useNotify";
import { EMAIL_FORMAT_HINT, isValidEmail } from "@/constants/contactMeta";
import { getApiErrorMessage } from "@/types/api";
import { focusAfterPaint } from "@/utils/focusField";

const { toast } = useNotify();

const email = ref("");
const loading = ref(false);
const submitted = ref(false);
const formError = ref("");
const formErrorEl = useTemplateRef<HTMLElement>("formErrorAlert");

const emailTone = computed<"error" | undefined>(() => {
  if (!email.value.trim()) return undefined;
  return isValidEmail(email.value) ? undefined : "error";
});
const emailError = computed(() => (emailTone.value === "error" ? EMAIL_FORMAT_HINT : undefined));

async function handleSubmit(): Promise<void> {
  if (loading.value) return;
  const normalized = email.value.trim();
  if (!isValidEmail(normalized)) {
    formError.value = normalized ? EMAIL_FORMAT_HINT : "Enter your email.";
    await focusAfterPaint(() => formErrorEl.value);
    return;
  }

  loading.value = true;
  formError.value = "";
  try {
    await api.post("/auth/forgot-password", { email: normalized });
    submitted.value = true;
    toast("If the email exists, a reset link was sent", "success");
  } catch (err) {
    formError.value = getApiErrorMessage(err, "Request failed");
    toast(formError.value, "error");
    await focusAfterPaint(() => formErrorEl.value);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <AuthPageShell title="forgot password?" title-to="/forgot-password" back-to="/login">
    <section class="overflow-hidden rounded-xl bg-surface-card p-6">
      <div v-if="submitted" class="space-y-4 text-center" role="status">
        <p class="text-sm text-surface-mid">
          Check your inbox — if an account exists for {{ email.trim() }}, you will receive a reset
          link shortly.
        </p>
        <RouterLink to="/login" class="nav-link inline-flex min-h-11 items-center text-sm">
          return to login
        </RouterLink>
      </div>

      <form v-else class="space-y-4" @submit.prevent="handleSubmit">
        <BaseInput
          v-model="email"
          type="email"
          name="email"
          autocomplete="email"
          spellcheck="false"
          label="email"
          placeholder="email@example.com"
          :tone="emailTone"
          :error="emailError"
          required
        />
        <p
          v-if="formError"
          ref="formErrorAlert"
          class="rounded-lg border border-status-error/40 bg-error-container/40 px-3 py-2 text-xs text-status-error"
          role="alert"
          tabindex="-1"
        >
          {{ formError }}
        </p>
        <BaseButton
          type="submit"
          variant="primary"
          class="w-full justify-center"
          :icon="false"
          :loading="loading"
          :disabled="loading"
        >
          <PaperPlaneIcon class-name="size-4 shrink-0" />
          {{ loading ? "sending…" : "send reset link" }}
        </BaseButton>
      </form>
    </section>
  </AuthPageShell>
</template>
