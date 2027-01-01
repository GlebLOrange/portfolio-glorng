<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import type { RouteLocationRaw } from "vue-router";

import BackLink from "@/components/ui/BackLink.vue";

import FieldHelp from "@/components/ui/FieldHelp.vue";
import ToolIcon from "@/components/icons/ToolIcon.vue";
import PageBreadcrumbs from "@/components/layout/PageBreadcrumbs.vue";
import type { BreadcrumbSegment } from "@/components/layout/PageShell.vue";
import { usePageChromeHeight } from "@/composables/usePageChromeHeight";

const props = withDefaults(
  defineProps<{
    title: string;
    breadcrumbs: BreadcrumbSegment[];
    backTo?: RouteLocationRaw;
    /** Skip sr-only h1 when the page renders its own visible heading. */
    omitHeading?: boolean;
    /** Render a visible editorial h1 + optional description subtitle below breadcrumbs. */
    visibleHeading?: boolean;
    /** Optional ToolIcon slug shown alongside the visible heading. */
    iconSlug?: string;
    /** Optional page help; shown as ? at the end of the crumb row (or subtitle when visibleHeading). */
    description?: string;
  }>(),
  {
    backTo: undefined,
    omitHeading: false,
    visibleHeading: false,
    iconSlug: undefined,
    description: undefined,
  },
);

/** Full trail: clickable parents + current page crumb. */
const displaySegments = computed((): BreadcrumbSegment[] => {
  if (props.breadcrumbs.length) return props.breadcrumbs;
  return [{ label: props.title }];
});

/** Root box → `--page-chrome-h` (sticky offsets, page-body min-height). */
const chromeRoot = ref<HTMLElement | null>(null);
const crumbRow = ref<HTMLElement | null>(null);
const backRailTop = ref(0);
const backRailHeight = ref(0);
usePageChromeHeight(chromeRoot);

/** Keep the fixed back rail on the crumb row while the page scrolls. */
function syncBackRail(): void {
  const row = crumbRow.value;
  if (!row) return;
  const rect = row.getBoundingClientRect();
  backRailTop.value = rect.top;
  backRailHeight.value = rect.height;
}

let crumbObserver: ResizeObserver | null = null;

onMounted(() => {
  syncBackRail();
  window.addEventListener("scroll", syncBackRail, { passive: true });
  window.addEventListener("resize", syncBackRail);
  if (typeof ResizeObserver === "function" && crumbRow.value) {
    crumbObserver = new ResizeObserver(syncBackRail);
    crumbObserver.observe(crumbRow.value);
  }
});

onBeforeUnmount(() => {
  crumbObserver?.disconnect();
  crumbObserver = null;
  window.removeEventListener("scroll", syncBackRail);
  window.removeEventListener("resize", syncBackRail);
});
</script>

<template>
  <!-- Transparent crumb row under nav; mt + min-h-11 keep crumbs clear of the fixed header
       and match BackLink control height so nothing clips at the top edge. -->
  <div ref="chromeRoot" class="relative -mx-6 mt-5 px-6">
    <div ref="crumbRow" class="flex min-h-11 min-w-0 items-center justify-between gap-3 py-2">
      <PageBreadcrumbs
        :segments="displaySegments"
        :elevated="!visibleHeading"
        class="min-w-0 flex-1"
      />
      <!-- Help stays in the crumb row. Back shares the header theme button’s column on desktop. -->
      <div class="flex shrink-0 items-center gap-2">
        <BackLink v-if="backTo && visibleHeading" :to="backTo" class="md:hidden" />
        <span
          v-if="description && !visibleHeading"
          data-testid="page-chrome-help"
          class="inline-flex shrink-0"
        >
          <FieldHelp size="sm" align="end" placement="top" :text="description" />
        </span>
      </div>
    </div>

    <!-- Desktop only: the fixed rail sits on the hamburger column below md. -->
    <div
      v-if="backTo"
      class="pointer-events-none fixed inset-x-0 z-20 hidden md:block"
      :style="{ top: `${backRailTop}px`, height: `${backRailHeight}px` }"
    >
      <div class="relative mx-auto h-full w-full">
        <BackLink
          :to="backTo"
          class="action-rail-outside-header pointer-events-auto absolute top-1/2 right-6 -translate-y-1/2"
        />
      </div>
    </div>

    <div
      v-if="visibleHeading && !omitHeading"
      class="mt-1 flex flex-wrap items-end justify-between gap-4 border-b border-outline-variant pb-4"
    >
      <div class="min-w-0 flex-1">
        <div class="flex flex-wrap items-center gap-2.5">
          <span
            v-if="iconSlug"
            class="inline-flex size-9 shrink-0 items-center justify-center rounded-xl border border-outline-variant bg-surface-container text-on-surface"
            aria-hidden="true"
          >
            <ToolIcon :slug="iconSlug" class="size-4" />
          </span>
          <h1 class="text-2xl font-semibold tracking-tight text-on-surface">{{ title }}</h1>
          <div v-if="$slots['header-meta']" class="flex flex-wrap items-center gap-2">
            <slot name="header-meta" />
          </div>
        </div>
        <p v-if="description" class="mt-1.5 max-w-2xl text-sm text-on-surface-variant">
          {{ description }}
        </p>
      </div>
      <div v-if="$slots['header-actions']" class="flex shrink-0 flex-wrap items-center gap-2">
        <slot name="header-actions" />
      </div>
    </div>
    <!-- Breadcrumbs are the visible chrome title; keep a real h1 for outline/AT -->
    <h1 v-else-if="!omitHeading" class="sr-only">{{ title }}</h1>
  </div>
</template>
