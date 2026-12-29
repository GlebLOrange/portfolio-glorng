<script setup lang="ts">
import { computed } from "vue";

import ToolIcon from "@/components/icons/ToolIcon.vue";
import type { BreadcrumbSegment } from "@/components/layout/PageShell.vue";
import { formatBreadcrumbLabel } from "@/utils/format";

const props = withDefaults(
  defineProps<{
    segments: BreadcrumbSegment[];
    /** Title-scale size on the current crumb only (when it substitutes for h1). */
    elevated?: boolean;
  }>(),
  { elevated: false },
);

/** Exact hub labels that get a ToolIcon in the trail. */
const CRUMB_ICONS: Record<string, string> = {
  tools: "tools",
  admin: "admin",
  news: "news",
  settings: "settings",
};

function crumbLabel(label: string): string {
  return formatBreadcrumbLabel(label);
}

function isCurrent(idx: number): boolean {
  return idx === props.segments.length - 1;
}

function crumbIconSlug(label: string): string | null {
  return CRUMB_ICONS[crumbLabel(label)] ?? null;
}

function currentClass(linked = false): string {
  const hover = linked ? " transition-colors hover:text-accent-coral" : "";
  if (props.elevated) {
    return `page-breadcrumb nav-current inline-flex min-h-11 max-w-full items-center gap-1.5 truncate text-xl font-bold leading-none text-surface-light${hover}`;
  }
  return `page-breadcrumb inline-flex items-center gap-1.5 font-mono text-xs font-medium text-surface-light${hover}`;
}

const ancestorClass = computed(() =>
  props.elevated
    ? "page-breadcrumb inline-flex min-h-11 items-center gap-1.5 text-sm text-surface-mid transition-colors hover:text-accent-coral"
    : "page-breadcrumb inline-flex min-h-11 items-center gap-1.5 font-mono text-xs text-surface-mid transition-colors hover:text-accent-coral",
);
</script>

<template>
  <nav aria-label="breadcrumb" class="page-breadcrumb min-w-0">
    <ol class="flex min-w-0 list-none items-center justify-start gap-2 p-0">
      <li
        v-for="(seg, idx) in segments"
        :key="`${idx}:${seg.label}`"
        class="flex min-w-0 items-center gap-2"
        :class="isCurrent(idx) ? 'min-w-0 shrink' : 'shrink-0'"
      >
        <RouterLink
          v-if="seg.to"
          :to="seg.to"
          class="relative z-10 inline-flex min-h-11 min-w-0 cursor-pointer items-center rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
          :aria-current="isCurrent(idx) ? 'page' : undefined"
          :title="crumbLabel(seg.label)"
        >
          <span :class="isCurrent(idx) ? currentClass(true) : ancestorClass">
            <ToolIcon
              v-if="crumbIconSlug(seg.label)"
              :slug="crumbIconSlug(seg.label)!"
              class="size-4 shrink-0"
            />
            {{ crumbLabel(seg.label) }}
          </span>
        </RouterLink>
        <span v-else :class="currentClass()" aria-current="page" :title="crumbLabel(seg.label)">
          <ToolIcon
            v-if="crumbIconSlug(seg.label)"
            :slug="crumbIconSlug(seg.label)!"
            class="size-4 shrink-0"
          />
          {{ crumbLabel(seg.label) }}
        </span>
        <span
          v-if="idx < segments.length - 1"
          class="page-breadcrumb inline-flex h-8 shrink-0 items-center px-0.5 text-xl leading-none text-surface-muted"
          aria-hidden="true"
          >·</span
        >
      </li>
    </ol>
  </nav>
</template>
