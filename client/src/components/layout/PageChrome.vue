<script setup lang="ts">
import { computed, ref } from "vue";
import type { RouteLocationRaw } from "vue-router";

import BackLink from "@/components/ui/BackLink.vue";

import FieldHelp from "@/components/ui/FieldHelp.vue";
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
    /** Optional page help; shown as ? at the end of the crumb row. */
    description?: string;
  }>(),
  {
    backTo: undefined,
    omitHeading: false,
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
usePageChromeHeight(chromeRoot);
</script>

<template>
  <!-- Transparent crumb row under nav; mt + min-h-11 keep crumbs clear of the fixed header
       and match BackLink control height so nothing clips at the top edge. -->
  <div ref="chromeRoot" class="relative -mx-6 mt-5 px-6">
    <div class="relative flex min-h-11 min-w-0 items-center justify-start py-2">
      <PageBreadcrumbs
        :segments="displaySegments"
        :elevated="true"
        class="min-w-0 max-w-full"
      />
      <!-- Breadcrumbs are the visible chrome title; keep a real h1 for outline/AT -->
      <h1 v-if="!omitHeading" class="sr-only">{{ title }}</h1>
      <span
        v-if="description"
        data-testid="page-chrome-help"
        class="absolute right-0 top-1/2 inline-flex -translate-y-1/2 shrink-0"
      >
        <FieldHelp size="sm" align="end" placement="top" :text="description" />
      </span>
    </div>

    <!-- Same right gutter as theme toggle / to-top / to-bottom (scroll-rail-end). -->
    <BackLink
      v-if="backTo"
      :to="backTo"
      class="shell-outside-end top-1/2 -translate-y-1/2"
    />
  </div>
</template>
