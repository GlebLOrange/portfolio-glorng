<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";

import PageShell from "@/components/layout/PageShell.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import { useNotify } from "@/composables/useNotify";
import { EMAIL_FORMAT_HINT, isValidEmail } from "@/constants/contactMeta";
import { useAuthStore } from "@/stores/auth";
import { getApiErrorMessage } from "@/types/api";
import { focusAfterPaint, focusEditableField } from "@/utils/focusField";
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

  if (!isValidEmail(email.value)) {
    formError.value = email.value.trim() ? EMAIL_FORMAT_HINT : "Enter your email.";
    await nextTick();
    focusEditableField(formEl.value);
    return;
  }
  if (!password.value) {
    formError.value = "Enter your password.";
    await nextTick();
    const pwd = formEl.value?.querySelector<HTMLElement>('input[type="password"]');
    pwd?.focus() ?? focusEditableField(formEl.value);
    return;
  }

  loading.value = true;
  try {
    await auth.login(email.value, password.value);
    toast("Logged in successfully", "success");
    router.push(safeRedirectPath(route.query.redirect));
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
    formError.value = friendlyLoginError(getApiErrorMessage(err, "Invalid email or password"));
    toast(formError.value, "error");
    await focusAfterPaint(() => formErrorEl.value);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <PageShell
    title="login"
    :breadcrumbs="[{ label: 'login', to: '/login' }]"
    back-to="/"
    body-width="column"
    omit-heading
  >
    <div class="mx-auto w-full max-w-sm">
      <section
        class="overflow-hidden rounded-lg border border-surface-border bg-surface-card text-surface-light"
      >
        <div class="border-b border-surface-border bg-surface-card px-6 py-5">
          <p class="text-xs font-semibold uppercase tracking-[0.24em] text-tertiary">admin-only</p>
          <h1 class="mt-2 text-pretty text-3xl font-bold tracking-tight text-surface-light">
            Sign in for tests
          </h1>
          <p class="mt-3 text-sm leading-6 text-surface-muted">
            Public registration is closed. Only the seeded site admin can start a session.
          </p>
        </div>

        <div class="space-y-6 px-6 py-6">
          <div
            class="rounded-lg border border-surface-border bg-surface-grid p-4 text-sm leading-6 text-surface-sage"
          >
            <p class="font-medium text-surface-light">Operator sign-in for this site.</p>
            <p class="mt-1">
              Need the public view instead?
              <RouterLink
                to="/"
                class="font-medium text-primary underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
              >
                Back to the portfolio
              </RouterLink>
            </p>
          </div>

          <form ref="loginForm" class="space-y-4" @submit.prevent="handleLogin">
            <BaseInput
              v-model="email"
              type="email"
              name="email"
              autocomplete="email"
              spellcheck="false"
              label="email"
              aria-label="email"
              placeholder="you@example.com…"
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
              class="w-full"
              :loading="loading"
              :disabled="loading"
              :icon="false"
            >
              {{ loading ? "signing in…" : "login" }}
            </BaseButton>
          </form>

          <div
            class="flex min-w-0 flex-wrap items-center justify-between gap-2 text-xs text-surface-muted"
          >
            <RouterLink
              to="/forgot-password"
              class="text-primary underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
            >
              forgot password?
            </RouterLink>
            <span class="min-w-0">No register link — accounts are seeded by the owner.</span>
          </div>
        </div>
      </section>
    </div>
  </PageShell>
</template>
