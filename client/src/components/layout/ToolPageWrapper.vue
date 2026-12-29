<script setup lang="ts">
import { computed } from "vue";
import type { RouteLocationRaw } from "vue-router";

import PageShell, { type BreadcrumbSegment } from "@/components/layout/PageShell.vue";
import { formatBreadcrumbLabel } from "@/utils/format";

export type ToolWrapperWidth = "sm" | "md" | "lg" | "full";

const props = withDefaults(
  defineProps<{
    /** Visible tool title (lowercase per chrome convention). */
    title: string;
    /** Optional ToolIcon slug displayed in the M3 header band. */
    slug?: string;
    /** Concise sentence-case description shown beneath the title. */
    description?: string;
    /** Root hub for default breadcrumbs and back link. */
    hub?: "tools" | "admin";
    /** Optional explicit breadcrumb trail (overrides hub default). */
    breadcrumbs?: BreadcrumbSegment[];
    /** Back navigation target (defaults to hub root). */
    backTo?: RouteLocationRaw;
    /**
     * Primary container width when framed is true:
     * sm (max-w-md), md (max-w-xl), lg (max-w-3xl), full (w-full).
     */
    width?: ToolWrapperWidth;
    /**
     * Wrap primary slot in an M3 tonal outlined surface container.
     * Set false for multi-panel or table workspaces to avoid nested cards.
     */
    framed?: boolean;
    /** Extra classes forwarded to PageShell root. */
    shellClass?: string;
  }>(),
  {
    slug: undefined,
    description: undefined,
    hub: "tools",
    breadcrumbs: undefined,
    backTo: undefined,
    width: "full",
    framed: true,
    shellClass: "",
  },
);

const resolvedBackTo = computed<RouteLocationRaw>(
  () => props.backTo ?? (props.hub === "admin" ? "/admin" : "/tools"),
);

const resolvedBreadcrumbs = computed<BreadcrumbSegment[]>(() => {
  if (props.breadcrumbs?.length) return props.breadcrumbs;
  const label = formatBreadcrumbLabel(props.title);
  if (props.hub === "admin") {
    return label === "admin"
      ? [{ label: "admin", to: "/admin" }]
      : [{ label: "admin", to: "/admin" }, { label }];
  }
  return [{ label: "tools", to: "/tools" }, { label }];
});

const frameWidthClass = computed(() => {
  switch (props.width) {
    case "sm":
      return "mx-auto w-full max-w-md";
    case "md":
      return "mx-auto w-full max-w-xl";
    case "lg":
      return "mx-auto w-full max-w-3xl";
    case "full":
      return "w-full max-w-none";
    default: {
      const exhaustive: never = props.width;
      return exhaustive;
    }
  }
});
</script>

<template>
  <PageShell
    :title="title"
    :breadcrumbs="resolvedBreadcrumbs"
    :back-to="resolvedBackTo"
    :description="description"
    :icon-slug="slug"
    :shell-class="shellClass"
    body-width="column"
    :visible-heading="true"
  >
    <template v-if="$slots.meta" #header-meta>
      <slot name="meta" />
    </template>
    <template v-if="$slots.actions" #header-actions>
      <slot name="actions" />
    </template>

    <div class="flex w-full min-w-0 flex-col gap-6">
      <section
        v-if="framed"
        data-testid="tool-wrapper-frame"
        class="@container min-w-0 rounded-2xl border border-outline-variant bg-surface-container-low p-5 sm:p-6"
        :class="frameWidthClass"
      >
        <slot />
      </section>
      <div v-else data-testid="tool-wrapper-unframed" class="w-full min-w-0">
        <slot />
      </div>

      <div v-if="$slots.secondary" data-testid="tool-wrapper-secondary" class="w-full min-w-0">
        <slot name="secondary" />
      </div>
    </div>

    <template v-if="$slots.footer" #footer>
      <slot name="footer" />
    </template>
  </PageShell>
</template>
