<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { RouterLink } from "vue-router";

import { useCachedApi } from "@/composables/useCachedApi";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import type { EcosystemProbe, EcosystemStatusResponse } from "@/types";
import { isManagedSurface, isResumeSurface } from "@/utils/publicSurface";

const STATUS_TTL_MS = 15_000;

withDefaults(
  defineProps<{
    compact?: boolean;
    /** Omit the card completely when telemetry is offline (avoids empty noise on /tools). */
    hideWhenOffline?: boolean;
  }>(),
  { compact: false, hideWhenOffline: false },
);

const {
  data,
  loading,
  fetch: fetchStatus,
} = useCachedApi<EcosystemStatusResponse>("/status/ecosystem", STATUS_TTL_MS);
const failed = ref(false);

const portfolioTools = usePortfolioTools();
const canOpenTools = computed(
  () => !isResumeSurface && (!isManagedSurface || portfolioTools.hasEnabledTools.value),
);

const isAvailable = computed(() => !failed.value && data.value?.available === true);
const services = computed(() => (isAvailable.value ? (data.value?.services ?? []) : []));
const upCount = computed(() => data.value?.counts.up ?? 0);
const totalCount = computed(() => data.value?.service_count ?? services.value.length);

const updatedLabel = computed(() => {
  const raw = data.value?.at;
  if (!raw) return null;
  const dt = new Date(raw);
  if (Number.isNaN(dt.getTime())) return null;
  return dt.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
});

function probeDotClass(probe: EcosystemProbe, sync: string): string {
  if (sync === "syncing") return "bg-status-warning";
  switch (probe) {
    case "up":
      return "bg-status-success";
    case "down":
      return "bg-status-error";
    default:
      return "bg-text-muted";
  }
}

function probeLabel(probe: EcosystemProbe, sync: string): string {
  if (sync === "syncing") return "syncing";
  return probe;
}

async function load(): Promise<void> {
  failed.value = false;
  try {
    await fetchStatus();
  } catch {
    failed.value = true;
  }
}

onMounted(() => {
  void load();
  if (isManagedSurface) {
    void portfolioTools.load();
  }
});
</script>

<template>
  <RouterLink
    v-if="compact && isAvailable && canOpenTools"
    to="/tools#live-systems"
    class="inline-flex items-center gap-2 rounded-full border border-transparent bg-surface-card px-3 py-1.5 text-xs text-text-muted outline-none transition-colors hover:text-surface-light focus-visible:ring-2"
    :class="FOCUS_RING_DEFAULT"
    data-testid="ecosystem-strip"
  >
    <span class="size-2 shrink-0 rounded-full bg-status-success" aria-hidden="true" />
    <span class="tabular-nums">{{ upCount }}/{{ totalCount }} live systems up</span>
    <span class="text-surface-sage" aria-hidden="true">→</span>
  </RouterLink>

  <span
    v-else-if="compact && isAvailable"
    class="inline-flex items-center gap-2 rounded-full border border-transparent bg-surface-card px-3 py-1.5 text-xs text-text-muted"
    data-testid="ecosystem-strip"
  >
    <span class="size-2 shrink-0 rounded-full bg-status-success" aria-hidden="true" />
    <span class="tabular-nums">{{ upCount }}/{{ totalCount }} live systems up</span>
  </span>

  <section
    v-else-if="!compact && (!hideWhenOffline || isAvailable)"
    aria-labelledby="live-systems-heading"
    class="rounded-xl border border-transparent bg-surface-card p-4"
    data-testid="ecosystem-card"
  >
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <div>
        <h2 id="live-systems-heading" class="m-0 text-sm font-semibold text-surface-light">
          live systems
        </h2>
        <p class="m-0 mt-0.5 text-xs text-text-muted">live service health across deployed apps</p>
      </div>
      <span
        v-if="isAvailable"
        class="inline-flex items-center gap-1.5 text-xs font-medium text-surface-sage tabular-nums"
      >
        <span class="size-2 rounded-full bg-status-success" aria-hidden="true" />
        {{ upCount }}/{{ totalCount }} up
        <span v-if="updatedLabel" class="text-text-muted">· {{ updatedLabel }}</span>
      </span>
      <span v-else-if="!loading" class="text-xs text-text-muted">
        offline in this environment
      </span>
    </div>

    <p v-if="loading && !data" class="m-0 mt-3 text-xs text-text-muted">
      checking ecosystem status…
    </p>

    <p v-else-if="!isAvailable" class="m-0 mt-3 text-xs text-text-muted">
      live telemetry offline in this environment.
    </p>

    <ul v-else class="m-0 mt-3 grid list-none grid-cols-1 gap-2 p-0 sm:grid-cols-2">
      <li
        v-for="service in services"
        :key="service.id"
        class="flex items-center justify-between gap-3 rounded-lg bg-page/70 px-3 py-2 text-xs"
      >
        <span class="min-w-0 truncate text-surface-light">{{ service.name }}</span>
        <span class="inline-flex shrink-0 items-center gap-1.5 text-text-muted">
          <span
            class="size-1.5 rounded-full"
            :class="probeDotClass(service.probe, service.sync)"
            aria-hidden="true"
          />
          <span>{{ probeLabel(service.probe, service.sync) }}</span>
        </span>
      </li>
    </ul>
  </section>
</template>
