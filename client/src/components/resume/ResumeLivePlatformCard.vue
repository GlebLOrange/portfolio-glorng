<script setup lang="ts">
import { RouterLink } from "vue-router";

import ScrollArrowIcon from "@/components/icons/ScrollArrowIcon.vue";
import ToolIcon from "@/components/icons/ToolIcon.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";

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
    slug: "reviews",
    title: "visitor reviews",
    subtitle: "moderated public feedback showcase",
    to: "/reviews",
  },
];

const tileLinkClass =
  "flex min-h-14 w-max max-w-full items-center gap-3 rounded-xl border border-transparent bg-surface-card px-4 py-3 text-left text-accent-coral outline-none transition-colors duration-200 hover:border-accent-coral/40 hover:bg-surface-grid focus-visible:ring-2";
</script>

<template>
  <aside class="space-y-3" aria-labelledby="live-platform-heading">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <h3 id="live-platform-heading" class="text-base font-semibold text-surface-light">
        live on this site
      </h3>
      <RouterLink
        to="/tools"
        class="text-link inline-flex min-h-11 shrink-0 items-center gap-1 text-xs font-medium"
      >
        view all
        <ScrollArrowIcon direction="right" class-name="size-3.5" />
      </RouterLink>
    </div>

    <ul class="m-0 flex list-none flex-wrap gap-3 p-0">
      <li v-for="entry in PLATFORM_ENTRIES" :key="entry.slug" class="max-w-full">
        <RouterLink :to="entry.to" :class="[tileLinkClass, FOCUS_RING_DEFAULT]">
          <span
            class="grid size-10 shrink-0 place-items-center rounded-lg bg-accent-coral/10 text-accent-coral"
            aria-hidden="true"
          >
            <ToolIcon :slug="entry.slug" class="size-5" />
          </span>
          <span class="whitespace-nowrap font-semibold leading-snug">
            {{ entry.title }}
          </span>
          <span class="sr-only"> — {{ entry.subtitle }}</span>
        </RouterLink>
      </li>
    </ul>
  </aside>
</template>
