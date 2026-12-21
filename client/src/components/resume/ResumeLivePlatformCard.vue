<script setup lang="ts">
import { RouterLink } from "vue-router";

import ScrollArrowIcon from "@/components/icons/ScrollArrowIcon.vue";
import ToolIcon from "@/components/icons/ToolIcon.vue";
import { Card } from "@/components/ui/card";

type PlatformEntry = {
  slug: string;
  title: string;
  subtitle: string;
  to: string;
};

const PLATFORM_ENTRIES: readonly PlatformEntry[] = [
  {
    slug: "news",
    title: "news digest",
    subtitle: "scheduled rss ingestion pipeline",
    to: "/news",
  },
  {
    slug: "url-shortener",
    title: "url shortener",
    subtitle: "fastapi + mongodb crud & redirects",
    to: "/shortener",
  },
  {
    slug: "weather",
    title: "weather & local time",
    subtitle: "cached upstream api proxy",
    to: "/weather",
  },
  {
    slug: "recipes",
    title: "recipes showcase",
    subtitle: "structured catalog & search ui",
    to: "/recipes",
  },
];
</script>

<template>
  <Card as="aside" surface="card" padding="compact" bordered class="flex h-full flex-col">
    <div class="mb-3 flex items-baseline justify-between gap-2">
      <h3 class="text-base font-semibold text-surface-light">live on this site</h3>
      <RouterLink
        to="/tools"
        class="text-link inline-flex min-h-11 shrink-0 items-center gap-1 text-xs font-medium"
      >
        view all
        <ScrollArrowIcon direction="right" class-name="size-3.5" />
      </RouterLink>
    </div>

    <ul class="m-0 flex flex-1 list-none flex-col divide-y divide-surface-border p-0">
      <li v-for="entry in PLATFORM_ENTRIES" :key="entry.slug">
        <RouterLink
          :to="entry.to"
          class="group flex min-h-14 items-center gap-3 rounded-lg px-2 py-2.5 transition-colors hover:bg-surface-grid focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
        >
          <span
            class="inline-flex size-9 shrink-0 items-center justify-center rounded-lg bg-primary/12 text-tertiary"
            aria-hidden="true"
          >
            <ToolIcon :slug="entry.slug" class="size-4" />
          </span>
          <span class="min-w-0 flex-1">
            <span class="block text-sm font-semibold text-surface-light group-hover:text-tertiary">
              {{ entry.title }}
            </span>
            <span class="block text-xs text-surface-muted">{{ entry.subtitle }}</span>
          </span>
          <ScrollArrowIcon
            direction="right"
            class-name="size-4 shrink-0 text-surface-muted transition-transform group-hover:translate-x-0.5 group-hover:text-tertiary"
          />
        </RouterLink>
      </li>
    </ul>
  </Card>
</template>
