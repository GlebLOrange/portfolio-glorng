<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, useRouter } from "vue-router";

import ToolIcon from "@/components/icons/ToolIcon.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import type { SmallToolTab } from "@/constants/smallToolTabs";
import { prefetchRoute } from "@/utils/routePrefetch";

const props = defineProps<{
  tools: SmallToolTab[];
}>();

const router = useRouter();

type HubCard = {
  id: string;
  label: string;
  to?: string;
  badge?: string;
  disabled?: boolean;
};

const hubCards = computed((): HubCard[] => {
  const cards: HubCard[] = props.tools.map((tab) => ({
    id: tab.id,
    label: tab.label,
    to: tab.to,
  }));
  cards.push({
    id: "unit-converter",
    label: "unit converter",
    badge: "Coming soon",
    disabled: true,
  });
  return cards;
});

function onCardIntent(to: string | undefined): void {
  if (to) prefetchRoute(router, to);
}

const liveCardClass =
  "flex min-h-14 items-center gap-3 rounded-xl border border-transparent bg-surface-card px-4 py-3 text-left text-accent-coral outline-none transition-colors duration-200 hover:border-accent-coral/40 hover:bg-surface-grid focus-visible:ring-2";

const disabledCardClass =
  "flex min-h-14 cursor-not-allowed items-center gap-3 rounded-xl border border-transparent bg-surface-grid/60 px-4 py-3 text-left text-surface-sage";
</script>

<template>
  <section id="utils" class="space-y-5" aria-label="Tools and services hub">
    <h1 class="min-w-0 truncate text-sm font-semibold text-surface-sage">
      tools &amp; services
    </h1>

    <ul
      class="m-0 grid list-none grid-cols-1 gap-3 p-0 sm:grid-cols-2"
      aria-label="Utility tools"
    >
      <li v-for="card in hubCards" :key="card.id">
        <RouterLink
          v-if="card.to && !card.disabled"
          :to="card.to"
          :class="[liveCardClass, FOCUS_RING_DEFAULT]"
          @mouseenter="onCardIntent(card.to)"
          @focus="onCardIntent(card.to)"
        >
          <span
            class="grid size-10 shrink-0 place-items-center rounded-lg bg-accent-coral/10 text-accent-coral"
            aria-hidden="true"
          >
            <ToolIcon :slug="card.id" class="size-5" />
          </span>
          <span class="min-w-0 font-semibold">{{ card.label }}</span>
        </RouterLink>
        <div
          v-else
          :class="disabledCardClass"
          role="group"
          aria-disabled="true"
          :aria-label="`${card.label}, ${card.badge ?? 'unavailable'}`"
        >
          <span
            class="grid size-10 shrink-0 place-items-center rounded-lg bg-surface-border/40 text-surface-sage"
            aria-hidden="true"
          >
            <ToolIcon :slug="card.id" class="size-5" />
          </span>
          <span class="min-w-0">
            <span class="font-semibold">{{ card.label }}</span>
            <span
              v-if="card.badge"
              class="ml-1.5 inline-block rounded-md bg-surface-border/50 px-1.5 py-0.5 text-xs font-medium text-surface-sage"
              >{{ card.badge }}</span
            >
          </span>
        </div>
      </li>
    </ul>
  </section>
</template>
