<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";

import AuthPageShell from "@/components/auth/AuthPageShell.vue";
import LockIcon from "@/components/icons/LockIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import { useNotify } from "@/composables/useNotify";
import { EMAIL_FORMAT_HINT, isValidEmail } from "@/constants/contactMeta";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import { useAuthStore } from "@/stores/auth";
import { getApiErrorMessage } from "@/types/api";
import { focusAfterPaint, focusEditableField } from "@/utils/focusField";
import { isConstrainedSurface } from "@/utils/publicSurface";
import { safeRedirectPath } from "@/utils/safeUrl";

const auth = useAuthStore();
const route = useRoute();
const router = useRouter();
const { toast } = useNotify();

const email = ref("");
const password = ref("");
const loading = ref(false);
const formError = ref("");
const formErrorEl = useTemplateRef<HTMLElement>("formErrorAlert");
const formEl = useTemplateRef<HTMLFormElement>("loginForm");

const showForgotPassword = !isConstrainedSurface;

const emailTone = computed<"error" | undefined>(() => {
  if (!email.value.trim()) return undefined;
  return isValidEmail(email.value) ? undefined : "error";
});

const emailError = computed(() => (emailTone.value === "error" ? EMAIL_FORMAT_HINT : undefined));

/** Map opaque reserved-TLD / special-use API detail into a clear login hint. */
function friendlyLoginError(raw: string): string {
  if (/special-use|reserved\s+name|reserved\s+TLD|\.test\b/i.test(raw)) {
    return "That email domain can't be used for sign-in. Use a real inbox address.";
  }
  return raw;
}

async function handleLogin(): Promise<void> {
  if (loading.value) return;
  formError.value = "";

  const normalizedEmail = email.value.trim();
  if (!isValidEmail(normalizedEmail)) {
    formError.value = normalizedEmail ? EMAIL_FORMAT_HINT : "Enter your email.";
    await nextTick();
    focusEditableField(formEl.value);
    return;
  }
  if (!password.value) {
    formError.value = "Enter your password.";
    await nextTick();
    const pwd = formEl.value?.querySelector<HTMLElement>('input[type="password"]');
    if (pwd) pwd.focus();
    else focusEditableField(formEl.value);
    return;
  }

  loading.value = true;
  try {
    await auth.login(normalizedEmail, password.value);
    toast("Signed in", "success");
    await router.push(safeRedirectPath(route.query.redirect));
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
    formError.value = friendlyLoginError(getApiErrorMessage(err, "Invalid email or password"));
    await focusAfterPaint(() => formErrorEl.value);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <AuthPageShell title="sign in" title-to="/login" back-to="/">
    <section class="overflow-hidden rounded-xl bg-surface-card p-6 text-surface-light">
      <form ref="loginForm" class="space-y-4" @submit.prevent="handleLogin">
        <BaseInput
          v-model="email"
          type="email"
          name="email"
          autocomplete="email"
          spellcheck="false"
          label="email"
          aria-label="email"
          placeholder="you@example.com"
          :tone="emailTone"
          :error="emailError"
          required
        />
        <BaseInput
          v-model="password"
          type="password"
          name="password"
          autocomplete="current-password"
          label="password"
          aria-label="password"
          placeholder="••••••••"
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
          :loading="loading"
          :disabled="loading"
          :icon="false"
        >
          <LockIcon class-name="size-4 shrink-0" />
          {{ loading ? "signing in…" : "sign in" }}
        </BaseButton>
      </form>

      <div
        class="mt-5 flex min-w-0 flex-wrap items-center gap-2 border-t border-surface-border pt-3 text-xs text-surface-muted"
        :class="showForgotPassword ? 'justify-between' : 'justify-end'"
      >
        <RouterLink
          v-if="showForgotPassword"
          to="/forgot-password"
          class="inline-flex min-h-11 items-center rounded text-primary underline underline-offset-4 outline-none focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
        >
          forgot password?
        </RouterLink>
        <RouterLink
          to="/"
          class="inline-flex min-h-11 items-center rounded text-primary underline underline-offset-4 outline-none focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
        >
          back to the portfolio
        </RouterLink>
      </div>
    </section>
  </AuthPageShell>
</template>
