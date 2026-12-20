<script setup lang="ts">
import { computed } from "vue";

import ClockIcon from "@/components/icons/ClockIcon.vue";
import DatabaseIcon from "@/components/icons/DatabaseIcon.vue";
import LocationIcon from "@/components/icons/LocationIcon.vue";
import { Card } from "@/components/ui/card";
import type { ResumeData } from "@/types";
import { buildGlanceStats } from "@/utils/resumeGlance";

const props = defineProps<{
  resume: ResumeData;
}>();

const stats = computed(() => buildGlanceStats(props.resume));

function iconFor(label: string) {
  const key = label.toLowerCase();
  if (key.includes("experience")) return ClockIcon;
  if (key.includes("case")) return DatabaseIcon;
  return LocationIcon;
}
</script>

<template>
  <Card
    v-if="stats.length || resume.location"
    as="aside"
    surface="card"
    padding="compact"
    bordered
    class="cv-print-entry flex h-full min-w-0 flex-col"
  >
    <h3 class="mb-3 text-base font-semibold text-surface-light">At a glance</h3>
    <ul class="m-0 flex list-none flex-col gap-3 p-0">
      <li v-for="stat in stats" :key="stat.label">
        <a
          :href="stat.href"
          class="group flex min-h-11 items-center gap-3 rounded-lg p-1.5 transition-colors hover:bg-surface-grid focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
        >
          <span
            class="inline-flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/12 text-tertiary"
            aria-hidden="true"
          >
            <component :is="iconFor(stat.label)" class-name="size-4" />
          </span>
          <span class="min-w-0">
            <span class="font-data block text-lg font-bold leading-tight text-surface-light group-hover:text-tertiary">
              {{ stat.value }}
            </span>
            <span class="block text-xs text-surface-muted">{{ stat.label }}</span>
          </span>
        </a>
      </li>

      <li v-if="resume.location" class="flex items-center gap-3 p-1.5">
        <span
          class="inline-flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/12 text-tertiary"
          aria-hidden="true"
        >
          <LocationIcon class-name="size-4" />
        </span>
        <span class="min-w-0">
          <span class="block text-sm font-semibold leading-tight text-surface-light">
            {{ resume.location }}
          </span>
          <span class="block text-xs text-surface-muted">EU · remote</span>
        </span>
      </li>
    </ul>
  </Card>
</template>
