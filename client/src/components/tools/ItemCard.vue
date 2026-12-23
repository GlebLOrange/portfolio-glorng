<script setup lang="ts">
import { computed } from "vue";

import { Card } from "@/components/ui/card";

export type DashboardSpan = 3 | 4 | 6 | 8 | 12;

const props = withDefaults(
  defineProps<{
    span?: DashboardSpan;
    title?: string;
  }>(),
  { span: 12, title: undefined },
);

const spanClass = computed(() => {
  switch (props.span) {
    case 3:
      return "lg:col-span-3";
    case 4:
      return "lg:col-span-4";
    case 6:
      return "lg:col-span-6";
    case 8:
      return "lg:col-span-8";
    case 12:
      return "lg:col-span-12";
    default: {
      const exhaustive: never = props.span;
      return exhaustive;
    }
  }
});
</script>

<template>
  <Card
    as="article"
    surface="card"
    padding="compact"
    class="@container flex min-h-0 min-w-0 flex-col"
    :class="spanClass"
  >
    <header
      v-if="title || $slots.header || $slots.actions"
      class="mb-3 flex flex-wrap items-baseline justify-between gap-2"
    >
      <div class="min-w-0">
        <h2 v-if="title" class="m-0 text-sm font-semibold text-surface-light">{{ title }}</h2>
        <slot name="header" />
      </div>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
        <slot name="actions" />
      </div>
    </header>
    <div class="min-w-0 flex-1">
      <slot />
    </div>
    <footer v-if="$slots.footer" class="mt-3">
      <slot name="footer" />
    </footer>
  </Card>
</template>
