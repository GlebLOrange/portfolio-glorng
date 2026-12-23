<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import PageShell from "@/components/layout/PageShell.vue";
import CalculatorPanel from "@/components/tools/CalculatorPanel.vue";
import DashboardGrid from "@/components/tools/DashboardGrid.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
import QrGeneratorPanel from "@/components/tools/QrGeneratorPanel.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import { useCachedApi } from "@/composables/useCachedApi";
import type { EcosystemProbe, EcosystemStatusResponse } from "@/types";
import { mapEcosystemKpis } from "@/utils/ecosystemKpis";

const STATUS_TTL_MS = 15_000;

const {
  data,
  loading,
  fetch: fetchStatus,
} = useCachedApi<EcosystemStatusResponse>("/status/ecosystem", STATUS_TTL_MS);
const failed = ref(false);

const kpis = computed(() => mapEcosystemKpis(failed.value ? null : data.value));
const isAvailable = computed(() => !failed.value && data.value?.available === true);
const services = computed(() => (isAvailable.value ? (data.value?.services ?? []) : []));

function probeLabel(probe: EcosystemProbe, sync: string): string {
  if (sync === "syncing") return "syncing";
  return probe;
}

function probeDotClass(probe: EcosystemProbe): string {
  switch (probe) {
    case "up":
      return "bg-surface-sage";
    case "down":
      return "bg-accent-coral";
    case "unknown":
      return "bg-text-muted";
    default: {
      const exhaustive: never = probe;
      return exhaustive;
    }
  }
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
});
</script>

<template>
  <PageShell
    title="template cards"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'template cards' }]"
    back-to="/tools"
    body-width="full"
  >
    <DashboardGrid>
      <ItemCard v-for="kpi in kpis" :key="kpi.id" :span="3" :title="kpi.label">
        <p class="m-0 font-data text-2xl tabular-nums text-surface-light">{{ kpi.value }}</p>
      </ItemCard>

      <ItemCard :span="8" title="chart">
        <EmptyState description="no chart series on this board" />
      </ItemCard>

      <ItemCard :span="4" title="services">
        <p v-if="loading && !data" class="m-0 text-xs text-text-muted">
          checking ecosystem status…
        </p>
        <p v-else-if="!isAvailable" class="m-0 text-xs text-text-muted">
          live telemetry offline in this environment.
        </p>
        <ul v-else class="m-0 flex list-none flex-col gap-2 p-0">
          <li
            v-for="service in services"
            :key="service.id"
            class="flex items-center justify-between gap-3 text-xs"
          >
            <span class="min-w-0 truncate text-surface-light">{{ service.name }}</span>
            <span class="inline-flex shrink-0 items-center gap-1.5 text-text-muted">
              <span
                class="size-1.5 rounded-full"
                :class="probeDotClass(service.probe)"
                aria-hidden="true"
              />
              <span>{{ probeLabel(service.probe, service.sync) }}</span>
            </span>
          </li>
        </ul>
      </ItemCard>

      <ItemCard :span="6" title="calculator">
        <CalculatorPanel />
      </ItemCard>

      <ItemCard :span="6" title="qr generator">
        <QrGeneratorPanel />
      </ItemCard>

      <ItemCard :span="12" title="table">
        <EmptyState description="no rows" />
      </ItemCard>
    </DashboardGrid>
  </PageShell>
</template>
