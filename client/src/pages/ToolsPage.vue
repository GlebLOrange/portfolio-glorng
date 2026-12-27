<script setup lang="ts">
import { computed, nextTick, onMounted, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import LiveEcosystemCard from "@/components/tools/LiveEcosystemCard.vue";
import ToolsCatalogSection from "@/components/tools/ToolsCatalogSection.vue";
import ToolsHubBoard from "@/components/tools/ToolsHubBoard.vue";
import ToolTileGrid from "@/components/tools/ToolTileGrid.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import { usePermissions } from "@/composables/usePermissions";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import { visibleSmallToolTabs } from "@/constants/smallToolTabs";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import {
  ADMIN_HUB_SERVICE_SLUGS,
  PLATFORM_SERVICES,
  publicToolsAsServices,
  resolveToolRoute,
  TOOLS_PAGE_EXTRA_SLUGS,
  type PlatformService,
} from "@/platform/services";
import { isAiChatEnabled, isExpensesEnabled } from "@/utils/featureFlags";
import { isManagedSurface } from "@/utils/publicSurface";
import {
  groupServicesForToolsPage,
  toolsPageChipForSlug,
  withoutUtilsTabPeers,
  type ToolsPageSection,
} from "@/utils/toolsPageGroups";

const route = useRoute();
const router = useRouter();
const { can, canAccess, isSuperuser } = usePermissions();
const portfolioTools = usePortfolioTools();

type NoticeKey = "expenses" | "aichat" | "access";

/** Redirect notices (`?expenses=off`, `?aichat=off`, `?access=denied`). */
const NOTICES: { key: NoticeKey; value: string; text: string }[] = [
  { key: "expenses", value: "off", text: "Expenses are turned off on this deploy." },
  { key: "aichat", value: "off", text: "AI chat is turned off on this deploy." },
  {
    key: "access",
    value: "denied",
    text: "You do not have access to that admin tool. Pick something below, or ask the site owner.",
  },
];

const activeNotices = computed(() =>
  NOTICES.filter((notice) => String(route.query[notice.key] ?? "") === notice.value),
);

function dismissNotice(key: NoticeKey): void {
  const query = { ...route.query };
  delete query[key];
  void router.replace({ query });
}

/** Public + capability extras + (superuser-only) admin hub tiles — one list, slug-deduped. */
const visibleTools = computed((): PlatformService[] => {
  const bySlug = new Map<string, PlatformService>();

  for (const tool of publicToolsAsServices()) {
    if (tool.slug === "expenses" && !isExpensesEnabled()) continue;
    if (isManagedSurface && !portfolioTools.isToolEnabled(tool.slug)) continue;
    bySlug.set(tool.slug, tool);
  }

  if (isManagedSurface) {
    return [...bySlug.values()];
  }

  for (const tool of PLATFORM_SERVICES) {
    if (!TOOLS_PAGE_EXTRA_SLUGS.has(tool.slug)) continue;
    if (tool.slug === "expenses" && !isExpensesEnabled()) continue;
    if (!canAccess(tool.slug)) continue;
    bySlug.set(tool.slug, tool);
  }

  if (isSuperuser.value) {
    for (const tool of PLATFORM_SERVICES) {
      if (!ADMIN_HUB_SERVICE_SLUGS.has(tool.slug)) continue;
      if (tool.slug === "ai-chat" && !isAiChatEnabled()) continue;
      if (!tool.adminRoute) continue;
      if (bySlug.has(tool.slug)) continue;
      bySlug.set(tool.slug, tool);
    }
  }

  return [...bySlug.values()];
});

const sections = computed(() => groupServicesForToolsPage(visibleTools.value));

const tileSections = computed(() =>
  sections.value
    .filter((section) => section.category !== "utils")
    .map((section) => ({
      ...section,
      // Duplicate remover: utils hub cards must not also appear as content/server tiles.
      services: withoutUtilsTabPeers(section.services),
    }))
    .filter((section) => section.services.length > 0),
);

/** Utils for the hub board — public tools plus capability extras the visitor can open. */
const hubTools = computed(() => {
  const tabs = visibleSmallToolTabs({
    canAccess,
    isSuperuser: isManagedSurface ? false : isSuperuser.value,
    aiChatEnabled: isManagedSurface ? false : isAiChatEnabled(),
  });
  if (!isManagedSurface) return tabs;
  return tabs.filter((tab) => portfolioTools.isToolEnabled(tab.id));
});

const showHub = computed(() => hubTools.value.length > 0);

const hasAnyTools = computed(
  () => showHub.value || tileSections.value.some((section) => section.services.length > 0),
);

/** Rendered section ids (hub as utils + catalog) — used to validate #hash jumps. */
const sectionIds = computed((): string[] => [
  ...(showHub.value ? ["utils"] : []),
  ...tileSections.value.map((section) => section.category),
]);

function jumpToSection(id: string): void {
  if (!sectionIds.value.includes(id)) return;
  void nextTick(() => {
    const el = document.getElementById(id);
    if (!el) return;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView?.({ behavior: reduce ? "auto" : "smooth", block: "start" });
    if (id !== "utils") {
      document.getElementById(`${id}-heading`)?.focus({ preventScroll: true });
    }
  });
}

function hashSectionId(hash: string | undefined): string {
  return (hash ?? "").replace(/^#/, "").slice(0, 32);
}

onMounted(() => {
  if (isManagedSurface) {
    void portfolioTools.load();
  }
  const id = hashSectionId(route.hash);
  if (id) jumpToSection(id);
});

/** External hash navigation (link click / back-forward) — toggles never write the hash. */
watch(
  () => route.hash,
  (hash) => {
    const id = hashSectionId(hash);
    if (id) jumpToSection(id);
  },
);

function toolRoute(tool: PlatformService): string {
  return resolveToolRoute(tool, can);
}

function sectionCount(section: ToolsPageSection): number {
  return section.services.length;
}
</script>

<template>
  <PageShell
    title="tools & services"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }]"
    back-to="/"
    body-width="column"
    surface="editorial"
    visible-heading
    description="Live public utilities running on this FastAPI + Vue stack."
  >
    <div
      v-for="notice in activeNotices"
      :key="notice.key"
      class="mb-4 flex items-start gap-2 rounded-xl border border-transparent bg-surface-card px-3 py-2 text-sm text-surface-sage"
      role="status"
      :data-notice="notice.key"
    >
      <p class="min-w-0 flex-1">{{ notice.text }}</p>
      <button
        type="button"
        class="-my-1 -mr-1 grid size-11 shrink-0 place-items-center rounded-md text-text-muted outline-none hover:text-surface-light focus-visible:ring-2"
        :class="FOCUS_RING_DEFAULT"
        aria-label="dismiss notice"
        @click="dismissNotice(notice.key)"
      >
        <CloseIcon class-name="size-4" />
      </button>
    </div>

    <EmptyState v-if="!hasAnyTools" description="no tools available right now.">
      <template #action>
        <RouterLink
          to="/"
          class="inline-flex min-h-11 items-center rounded-lg bg-accent-coral px-4 text-sm font-semibold text-on-accent outline-none focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
          >back to portfolio</RouterLink
        >
      </template>
    </EmptyState>
    <div v-else class="space-y-6">
      <LiveEcosystemCard id="live-systems" />
      <ToolsHubBoard v-if="showHub" :tools="hubTools" />
      <ToolsCatalogSection
        v-for="section in tileSections"
        :id="section.category"
        :key="section.category"
        :label="section.label"
        :count="sectionCount(section)"
        :collapsible="false"
      >
        <ToolTileGrid
          presentation="public"
          :sections="[section]"
          :show-category-headings="false"
          :section-ids="false"
          :resolve-route="toolRoute"
          :tile-chip="toolsPageChipForSlug"
        />
      </ToolsCatalogSection>
    </div>
  </PageShell>
</template>
