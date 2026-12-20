<script setup lang="ts">
import { computed, ref } from "vue";

import { Card } from "@/components/ui/card";
import { PORTFOLIO_CV_CHIP_CLASS } from "@/constants/portfolioSections";
import type { SkillGroup } from "@/types";

const props = withDefaults(
  defineProps<{
    skills: SkillGroup[];
    layout?: "list" | "grid";
  }>(),
  {
    layout: "list",
  },
);

const activeCategory = ref("all");

const categories = computed(() => props.skills.map((group) => group.category));

const visibleSkills = computed(() => {
  if (activeCategory.value === "all") {
    return props.skills.flatMap((group) =>
      group.items.map((item) => ({ item, category: group.category })),
    );
  }
  const group = props.skills.find((entry) => entry.category === activeCategory.value);
  return (group?.items ?? []).map((item) => ({ item, category: group?.category ?? "" }));
});

function setCategory(category: string): void {
  activeCategory.value = category;
}
</script>

<template>
  <Card
    v-if="layout === 'list'"
    surface="card"
    padding="compact"
    bordered
    class="cv-print-entry h-full min-w-0"
  >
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

  <div v-else class="bento-card cv-print-entry min-w-0 p-6 sm:p-7">
    <div class="mb-6">
      <h3 class="text-lg font-semibold tracking-tight text-surface-light">Core Tech Stack</h3>
      <p class="mt-0.5 text-sm text-surface-muted">
        Production-tested tools across backend, data, frontend, and infra.
      </p>
    </div>

    <div
      class="mb-6 flex flex-wrap gap-1.5 print:hidden"
      role="tablist"
      aria-label="Skill categories"
    >
      <button
        type="button"
        role="tab"
        class="min-h-11 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
        :class="
          activeCategory === 'all'
            ? 'bg-primary text-on-primary'
            : 'border border-surface-border bg-page text-surface-muted hover:text-surface-light'
        "
        :aria-selected="activeCategory === 'all'"
        @click="setCategory('all')"
      >
        All
      </button>
      <button
        v-for="category in categories"
        :key="category"
        type="button"
        role="tab"
        class="min-h-11 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
        :class="
          activeCategory === category
            ? 'bg-primary text-on-primary'
            : 'border border-surface-border bg-page text-surface-muted hover:text-surface-light'
        "
        :aria-selected="activeCategory === category"
        @click="setCategory(category)"
      >
        {{ category }}
      </button>
    </div>

    <ul class="m-0 flex list-none flex-wrap gap-2 p-0">
      <li
        v-for="entry in visibleSkills"
        :key="`${entry.category}-${entry.item}`"
        :class="[PORTFOLIO_CV_CHIP_CLASS, 'text-xs']"
      >
        {{ entry.item }}
      </li>
    </ul>
  </div>
</template>
