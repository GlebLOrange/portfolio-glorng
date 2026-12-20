<script setup lang="ts">
import { computed } from "vue";

import { cookieConsentState } from "@/composables/useCookieConsentState";
import { isFirebaseAnalyticsEnabled } from "@/constants/firebase";
import { isSentryEnabled } from "@/constants/sentry";

interface StatusPill {
  label: string;
  value: string;
  active: boolean;
}

const pills = computed<StatusPill[]>(() => {
  const list: StatusPill[] = [{ label: "essential", value: "active", active: true }];
  if (isFirebaseAnalyticsEnabled) {
    list.push({
      label: "analytics",
      value: cookieConsentState.value.analytics ? "on" : "off",
      active: cookieConsentState.value.analytics,
    });
  }
  if (isSentryEnabled) {
    list.push({
      label: "monitoring",
      value: cookieConsentState.value.monitoring ? "on" : "off",
      active: cookieConsentState.value.monitoring,
    });
  }
  return list;
});
</script>

<template>
  <ul class="flex flex-wrap items-center gap-2" aria-label="Cookie consent status">
    <li
      v-for="pill in pills"
      :key="pill.label"
      class="inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs"
      :class="
        pill.active
          ? 'border-status-success/40 bg-status-success/10 text-surface-light'
          : 'border-surface-border bg-surface-card text-surface-mid'
      "
    >
      <span
        class="size-1.5 rounded-full"
        :class="pill.active ? 'bg-status-success' : 'bg-surface-muted'"
        aria-hidden="true"
      />
      <span>{{ pill.label }}: {{ pill.value }}</span>
    </li>
  </ul>
</template>
