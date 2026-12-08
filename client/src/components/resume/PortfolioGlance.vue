<script setup lang="ts">
import { computed } from "vue";

import { Card } from "@/components/ui/card";
import { PORTFOLIO_CV_TILE_CLASS } from "@/constants/portfolioSections";
import type { ResumeData } from "@/types";
import { buildGlanceStats } from "@/utils/resumeGlance";

const props = defineProps<{
  resume: ResumeData;
}>();

const stats = computed(() => buildGlanceStats(props.resume));
</script>

<template>
  <div
    v-if="stats.length"
    class="grid h-full min-h-0 auto-rows-fr grid-cols-1 justify-items-stretch gap-2"
    :class="stats.length >= 3 ? 'sm:grid-cols-2 lg:grid-cols-3' : ''"
  >
    <Card
      v-for="stat in stats"
      :key="stat.label"
      as="a"
      :href="stat.href"
      variant="dense"
      hoverable
      :class="['flex h-full min-h-0 w-full max-w-[14rem] min-w-0 flex-col', PORTFOLIO_CV_TILE_CLASS]"
    >
      <p class="text-label text-accent-coral mb-1">{{ stat.label }}</p>
      <p class="font-data mb-1 text-2xl font-semibold tracking-tight text-surface-light">
        {{ stat.value }}
      </p>
      <p class="text-meta">{{ stat.detail }}</p>
    </Card>
  </div>
</template>
