<script setup lang="ts">
import { Card } from "@/components/ui/card";
import { PORTFOLIO_CV_CHIP_CLASS } from "@/constants/portfolioSections";
import type { SkillGroup } from "@/types";

defineProps<{
  skills: SkillGroup[];
}>();
</script>

<template>
  <Card surface="card" padding="compact" bordered class="cv-print-entry h-full min-w-0">
    <h3 class="mb-3 text-base font-semibold text-surface-light">Key skills</h3>
    <dl class="m-0 divide-y divide-surface-border/70 p-0">
      <div
        v-for="group in skills"
        :key="group.category"
        class="grid grid-cols-1 gap-x-4 gap-y-2 py-2.5 first:pt-0 last:pb-0 sm:grid-cols-[7.5rem_minmax(0,1fr)] sm:items-start"
      >
        <dt class="pt-0.5 text-xs font-semibold text-surface-light">
          {{ group.category }}
        </dt>
        <dd class="m-0 min-w-0">
          <ul class="m-0 flex list-none flex-wrap gap-1.5 p-0">
            <li
              v-for="item in group.items"
              :key="item"
              :class="[PORTFOLIO_CV_CHIP_CLASS, 'text-xs']"
            >
              {{ item }}
            </li>
          </ul>
        </dd>
      </div>
    </dl>
  </Card>
</template>
