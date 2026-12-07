<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef } from "vue";
import { RouterLink, useRouter } from "vue-router";

import SearchIcon from "@/components/icons/SearchIcon.vue";
import ToolIcon from "@/components/icons/ToolIcon.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import type { SmallToolTab } from "@/constants/smallToolTabs";
import { prefetchRoute } from "@/utils/routePrefetch";

const props = defineProps<{
  tools: SmallToolTab[];
}>();

const router = useRouter();
const query = ref("");
const searchOpen = ref(false);
const searchInput = useTemplateRef<HTMLInputElement>("searchInput");

async function openSearch(): Promise<void> {
  searchOpen.value = true;
  await nextTick();
  searchInput.value?.focus();
}

function onSearchBlur(): void {
  if (!query.value.trim()) searchOpen.value = false;
}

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
    label: titleCase(tab.label),
    to: tab.to,
  }));
  cards.push({
    id: "unit-converter",
    label: "Unit Converter",
    badge: "Coming soon",
    disabled: true,
  });
  return cards;
});

const filteredCards = computed(() => {
  const q = query.value.trim().toLowerCase();
  if (!q) return hubCards.value;
  return hubCards.value.filter(
    (card) =>
      card.label.toLowerCase().includes(q) ||
      card.id.toLowerCase().includes(q) ||
      (card.badge?.toLowerCase().includes(q) ?? false),
  );
});

const filterStatus = computed(() => {
  const q = query.value.trim();
  if (!q) return "";
  const n = filteredCards.value.length;
  if (n === 0) return "No tools match that search.";
  return `${n} tool${n === 1 ? "" : "s"} match that search.`;
});

const LABEL_OVERRIDES: Record<string, string> = {
  "qr generator": "QR Generator",
  "url shortener": "URL Shortener",
  "ai chat": "AI Chat",
};

function titleCase(label: string): string {
  const key = label.toLowerCase();
  if (LABEL_OVERRIDES[key]) return LABEL_OVERRIDES[key]!;
  return label
    .split(" ")
    .map((part) => (part ? part[0]!.toUpperCase() + part.slice(1) : part))
    .join(" ");
}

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
    <div class="flex items-center gap-3 sm:gap-4">
      <h1 class="min-w-0 flex-1 truncate text-xl font-bold text-surface-light sm:text-2xl">
        Tools &amp; Services
      </h1>
      <div class="relative flex shrink-0 justify-end">
        <IconActionButton
          v-if="!searchOpen"
          quiet
          transparent-idle
          aria-label="Search tools and utilities"
          title="Search tools and utilities"
          @click="openSearch"
        >
          <SearchIcon class-name="size-4" />
        </IconActionButton>
        <div v-else class="w-[min(100vw-3rem,18rem)] sm:w-72">
          <label for="tools-hub-search" class="sr-only">Search tools and utilities</label>
          <span
            class="pointer-events-none absolute inset-y-0 left-3 grid place-items-center text-text-muted"
            aria-hidden="true"
          >
            <SearchIcon class-name="size-4" />
          </span>
          <input
            id="tools-hub-search"
            ref="searchInput"
            v-model="query"
            type="search"
            autocomplete="off"
            placeholder="Search tools..."
            class="min-h-11 w-full rounded-xl border border-surface-border bg-surface-card py-2 pl-10 pr-3 text-base text-surface-light outline-none placeholder:text-text-muted focus-visible:ring-2"
            :class="FOCUS_RING_DEFAULT"
            :aria-describedby="filterStatus ? 'tools-hub-filter-status' : undefined"
            @blur="onSearchBlur"
            @keydown.escape.prevent="
              query = '';
              searchOpen = false;
            "
          />
        </div>
        <p id="tools-hub-filter-status" class="sr-only" role="status" aria-live="polite">
          {{ filterStatus }}
        </p>
      </div>
    </div>

    <ul
      v-if="filteredCards.length"
      class="m-0 grid list-none grid-cols-1 gap-3 p-0 sm:grid-cols-2"
      aria-label="Utility tools"
    >
      <li v-for="card in filteredCards" :key="card.id">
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
    <p
      v-else
      class="rounded-xl border border-transparent bg-surface-card px-4 py-3 text-sm text-surface-sage"
      role="status"
    >
      No tools match that search. Try weather, calculator, or recipes.
    </p>
  </section>
</template>
