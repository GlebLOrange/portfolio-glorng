<script setup lang="ts">
import { computed } from "vue";
import type { RouteLocationRaw } from "vue-router";

import PageChrome from "@/components/layout/PageChrome.vue";
import PinnedToolsRow from "@/components/layout/PinnedToolsRow.vue";

export type BreadcrumbSegment = { label: string; to?: RouteLocationRaw };
export type PageBodyWidth = "full" | "content" | "column";

const props = withDefaults(
  defineProps<{
    title: string;
    breadcrumbs: BreadcrumbSegment[];
    backTo?: RouteLocationRaw;
    /**
     * Body width inside the shell: full (stretch), content (2-of-3 tiles),
     * column (centred tool/settings panel). Prefer this over narrow/tool.
     */
    bodyWidth?: PageBodyWidth;
    /** @deprecated Prefer bodyWidth="content". */
    narrow?: boolean;
    paddingY?: string;
    as?: "main" | "div";
    bodyClass?: string;
    /** Skip chrome sr-only h1 when the page renders its own visible heading. */
    omitHeading?: boolean;
    /** Render a visible editorial page heading + optional description inside chrome. */
    visibleHeading?: boolean;
    /** Optional ToolIcon slug forwarded to chrome when visibleHeading is true. */
    iconSlug?: string;
    /** Visual surface register for scoped editorial typography and rhythm. */
    surface?: "workspace" | "editorial";
    /** Optional page help forwarded to chrome as a ? tip. */
    description?: string;
    /** @deprecated Prefer bodyWidth="column". Wrap slot in page-tool-body. */
    tool?: boolean;
    /** Extra classes on the shell root, after page-shell. */
    shellClass?: string;
  }>(),
  {
    narrow: true,
    paddingY: "pb-8 md:pb-10",
    as: "div",
    bodyClass: "",
    omitHeading: false,
    visibleHeading: false,
    iconSlug: undefined,
    surface: "workspace",
    description: undefined,
    tool: false,
    bodyWidth: undefined,
    shellClass: "",
  },
);

const resolvedBodyWidth = computed<PageBodyWidth>(() => {
  if (props.bodyWidth) return props.bodyWidth;
  if (props.tool) return "column";
  if (props.narrow) return "content";
  return "full";
});

// Sitewide shell: max-w-5xl fluid width — all in .page-shell (no document min-width).
const shellClass = computed(() => ["page-shell", props.paddingY, props.shellClass].filter(Boolean));

const bodyClass = computed(() => [
  "page-body",
  resolvedBodyWidth.value === "content" && "page-body-content page-body-narrow",
  props.bodyClass,
]);
</script>

<template>
  <component :is="as" :class="shellClass" :data-surface="surface">
    <PageChrome
      :title="title"
      :breadcrumbs="breadcrumbs"
      :back-to="backTo"
      :omit-heading="omitHeading"
      :visible-heading="visibleHeading"
      :icon-slug="iconSlug"
      :description="description"
    >
      <template v-if="$slots['header-meta']" #header-meta>
        <slot name="header-meta" />
      </template>
      <template v-if="$slots['header-actions']" #header-actions>
        <slot name="header-actions" />
      </template>
    </PageChrome>
    <div :class="bodyClass">
      <PinnedToolsRow />
      <div v-if="resolvedBodyWidth === 'column'" class="page-tool-body">
        <slot />
      </div>
      <slot v-else />
      <div v-if="$slots.footer" class="page-body-footer">
        <slot name="footer" />
      </div>
    </div>
  </component>
</template>
