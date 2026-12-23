<script setup lang="ts">
import { computed } from "vue";
import { RouterLink } from "vue-router";

import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import ExternalLinkIcon from "@/components/icons/ExternalLinkIcon.vue";
import ToolIcon from "@/components/icons/ToolIcon.vue";
import { Card } from "@/components/ui/card";
import { publicTileBlurbForSlug, tileHintForSlug } from "@/constants/toolIntros";
import { ADMIN_HUB_DEMO_SLUGS, type PlatformService } from "@/platform/services";

export type ToolTileSection = {
  category: string;
  label: string;
  services: PlatformService[];
};

export type ToolTileChip = "demo" | "yours";

const props = withDefaults(
  defineProps<{
    sections: ToolTileSection[];
    /** Resolve in-app route for a service (Tools page). Ignored when service.external. */
    resolveRoute?: (tool: PlatformService) => string;
    gapClass?: string;
    /** When false, hide per-section category headings. */
    showCategoryHeadings?: boolean;
    /** Use h3 when this grid sits under a parent section heading (e.g. “your tools”). */
    categoryHeading?: "h2" | "h3";
    /** Compact rhythm for ops hubs (admin); default keeps airier tools layout. */
    density?: "default" | "compact";
    /**
     * `public` — guest Tools catalog: larger touch targets, every-tile blurbs,
     * sentence-case "Label · N" counts.
     * `admin` — /admin hub: same heading pattern, one-line descriptions, demo chips.
     * Default keeps signed-in tile behavior (same heading + count).
     */
    presentation?: "default" | "public" | "admin";
    /** Optional per-slug chip (demo / yours). Admin omits this. */
    tileChip?: (slug: string) => ToolTileChip | undefined;
    /** Set false when a parent wrapper already owns the section id (avoids duplicate ids). */
    sectionIds?: boolean;
  }>(),
  {
    showCategoryHeadings: true,
    categoryHeading: "h2",
    density: "default",
    presentation: "default",
    sectionIds: true,
  },
);

const isPublicPresentation = computed(() => props.presentation === "public");
const isAdminPresentation = computed(() => props.presentation === "admin");

const sectionClass = computed(() =>
  props.showCategoryHeadings ? (props.density === "compact" ? "mb-6" : "mb-8") : "mb-0",
);

const headingClass = computed(() =>
  props.density === "compact"
    ? "mb-2 text-sm font-semibold text-surface-light"
    : "mb-3 text-sm font-semibold text-surface-light",
);

const tileTitleTag = computed(() => (props.categoryHeading === "h3" ? "h4" : "h3"));

const iconChipClass = computed(() => (props.density === "compact" ? "h-9 w-9" : "h-10 w-10"));

const tileTitleClass = computed(() =>
  isPublicPresentation.value
    ? "m-0 font-semibold leading-snug whitespace-nowrap text-accent-coral"
    : "text-sm font-semibold leading-snug break-words text-surface-light",
);

function tileTo(tool: PlatformService): string {
  if (isAdminPresentation.value) return tool.adminRoute;
  return props.resolveRoute ? props.resolveRoute(tool) : tool.adminRoute;
}

function tileLinkAttrs(
  tool: PlatformService,
): { href: string; target: string; rel: string } | { to: string } {
  if (tool.external) {
    return {
      href: tool.adminRoute,
      target: "_blank",
      rel: "noopener noreferrer",
    };
  }
  return { to: tileTo(tool) };
}

function toolCountLabel(count: number): string {
  return count === 1 ? "1 tool" : `${count} tools`;
}

/** Nested under a parent heading (e.g. “your tools”) — skip a lonely category label. */
function showSectionHeading(section: ToolTileSection): boolean {
  if (!props.showCategoryHeadings) return false;
  if (isAdminPresentation.value) return true;
  if (props.categoryHeading === "h3" && section.services.length === 1) return false;
  return true;
}

function tileHint(tool: PlatformService): string | undefined {
  if (isPublicPresentation.value || isAdminPresentation.value) {
    return publicTileBlurbForSlug(tool.slug);
  }
  return tileHintForSlug(tool.slug);
}

function chipFor(tool: PlatformService): ToolTileChip | undefined {
  if (isAdminPresentation.value) return undefined;
  return props.tileChip?.(tool.slug);
}

function showAdminDemoChip(tool: PlatformService): boolean {
  return isAdminPresentation.value && ADMIN_HUB_DEMO_SLUGS.has(tool.slug);
}
</script>

<template>
  <section
    v-for="section in sections"
    :id="sectionIds ? section.category : undefined"
    :key="section.category"
    class="min-w-0"
    :class="sectionClass"
  >
    <component :is="categoryHeading" v-if="showSectionHeading(section)" :class="headingClass">
      <span aria-hidden="true">{{ `${section.label} · ${section.services.length}` }}</span>
      <span class="sr-only"
        >{{ section.label }}, {{ toolCountLabel(section.services.length) }}</span
      >
    </component>
    <div
      class="page-launcher-grid"
      :class="gapClass"
      :data-density="density"
      :data-presentation="presentation"
    >
      <component
        :is="tool.external ? 'a' : RouterLink"
        v-for="tool in section.services"
        :key="tool.slug"
        class="page-tile group"
        v-bind="tileLinkAttrs(tool)"
      >
        <Card hoverable class="page-tile-card h-full w-full">
          <span
            class="grid shrink-0 place-items-center rounded-lg"
            :class="
              isPublicPresentation
                ? 'size-10 bg-accent-coral/10 text-accent-coral'
                : ['bg-surface-grid text-surface-light', iconChipClass]
            "
            aria-hidden="true"
          >
            <ToolIcon :slug="tool.slug" class="h-5 w-5" />
          </span>
          <span :class="isPublicPresentation ? 'min-w-0' : 'min-w-0 flex-1'">
            <span
              class="flex items-center gap-2"
              :class="isPublicPresentation ? 'flex-nowrap' : 'min-w-0 flex-wrap'"
            >
              <component :is="tileTitleTag" :class="tileTitleClass">
                {{ tool.name }}
                <ExternalLinkIcon
                  v-if="tool.external"
                  class-name="ml-1 inline-block size-3.5 align-[-0.125em] text-surface-mid"
                />
              </component>
              <span
                v-if="showAdminDemoChip(tool)"
                class="shrink-0 rounded border border-transparent bg-surface-grid px-1.5 py-0.5 text-xs font-medium text-surface-sage"
              >
                Demo
              </span>
              <span
                v-else-if="chipFor(tool)"
                class="shrink-0 rounded-lg border border-surface-border bg-surface-grid px-1.5 py-0.5 text-xs font-medium text-surface-light"
              >
                {{ chipFor(tool) }}
              </span>
            </span>
            <p
              v-if="tileHint(tool)"
              :class="
                isPublicPresentation
                  ? 'sr-only'
                  : [
                      'mt-0.5 text-xs leading-snug break-words text-surface-mid',
                      isAdminPresentation ? 'line-clamp-1' : 'line-clamp-2',
                    ]
              "
            >
              {{ tileHint(tool) }}
            </p>
            <span v-if="tool.external" class="sr-only">opens in a new tab</span>
          </span>
          <ChevronIcon
            v-if="!isPublicPresentation"
            direction="right"
            class-name="page-tile-chevron pointer-events-none size-4 text-surface-mid duration-200 group-hover:translate-x-0.5 group-hover:text-surface-light group-focus-visible:translate-x-0.5 group-focus-visible:text-surface-light"
          />
        </Card>
      </component>
    </div>
  </section>
</template>
