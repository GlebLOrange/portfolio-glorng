<script setup lang="ts">
import { RouterLink, useRouter } from "vue-router";

import ToolIcon from "@/components/icons/ToolIcon.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import type { SmallToolTab } from "@/constants/smallToolTabs";
import { prefetchRoute } from "@/utils/routePrefetch";

defineProps<{
  tools: SmallToolTab[];
}>();

const router = useRouter();

function onCardIntent(to: string): void {
  prefetchRoute(router, to);
}

const liveCardClass =
  "flex min-h-14 w-max max-w-full items-center gap-3 rounded-xl border border-transparent bg-surface-card px-4 py-3 text-left text-accent-coral outline-none transition-colors duration-200 hover:border-accent-coral/40 hover:bg-surface-grid focus-visible:ring-2";
</script>

<template>
  <section id="utils" class="space-y-5" aria-labelledby="utils-heading">
    <h2 id="utils-heading" class="min-w-0 truncate text-sm font-semibold text-surface-sage">
      tools &amp; services
    </h2>

    <ul class="m-0 flex list-none flex-wrap gap-3 p-0" aria-label="Utility tools">
      <li v-for="tab in tools" :key="tab.id" class="max-w-full">
        <RouterLink
          :to="tab.to"
          :class="[liveCardClass, FOCUS_RING_DEFAULT]"
          @mouseenter="onCardIntent(tab.to)"
          @focus="onCardIntent(tab.to)"
        >
          <span
            class="grid size-10 shrink-0 place-items-center rounded-lg bg-accent-coral/10 text-accent-coral"
            aria-hidden="true"
          >
            <ToolIcon :slug="tab.id" class="size-5" />
          </span>
          <span class="whitespace-nowrap font-semibold">{{ tab.label }}</span>
        </RouterLink>
      </li>
    </ul>
  </section>
</template>
