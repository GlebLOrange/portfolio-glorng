<script setup lang="ts">
import { computed, nextTick, onMounted, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import LiveEcosystemCard from "@/components/tools/LiveEcosystemCard.vue";
import ToolsCatalogSection from "@/components/tools/ToolsCatalogSection.vue";
import ToolTileGrid from "@/components/tools/ToolTileGrid.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import { usePermissions } from "@/composables/usePermissions";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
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
import { prefetchRoute } from "@/utils/routePrefetch";
import {
  groupServicesForToolsPage,
  toolsPageChipForSlug,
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

const isLoadingCatalog = computed(
  () => isManagedSurface && portfolioTools.loading.value && !portfolioTools.data.value,
);

/** Single unified tool list: public tools + capability extras + (superuser-only) admin hub tiles. */
const visibleTools = computed((): PlatformService[] => {
  const bySlug = new Map<string, PlatformService>();

  for (const tool of publicToolsAsServices()) {
    if (tool.slug === "expenses" && !isExpensesEnabled()) continue;
    if (isManagedSurface && !portfolioTools.isToolEnabled(tool.slug)) continue;
    bySlug.set(tool.slug, tool);
  }

  if (isManagedSurface) {
    if (portfolioTools.isToolEnabled("news") && !bySlug.has("news")) {
      const newsSvc = PLATFORM_SERVICES.find((tool) => tool.slug === "news");
      if (newsSvc) {
        bySlug.set("news", {
          ...newsSvc,
          name: "news digest",
          public: true,
          publicRoute: "/news",
          adminRoute: "/news",
        });
      }
    }
    const managedAuthTools: readonly {
      catalogSlug: string;
      serviceSlug: string;
      allowed: boolean;
    }[] = [
      { catalogSlug: "send-email", serviceSlug: "email", allowed: canAccess("email") },
      { catalogSlug: "expenses", serviceSlug: "expenses", allowed: canAccess("expenses") },
      {
        catalogSlug: "data-extract",
        serviceSlug: "data-extract",
        allowed: canAccess("data-extract"),
      },
      { catalogSlug: "file-share", serviceSlug: "file-share", allowed: canAccess("file-share") },
      {
        catalogSlug: "health-checker",
        serviceSlug: "health-checker",
        allowed: canAccess("health-checker"),
      },
      { catalogSlug: "ai-chat", serviceSlug: "ai-chat", allowed: isSuperuser.value },
    ];
    for (const entry of managedAuthTools) {
      if (
        portfolioTools.isToolEnabled(entry.catalogSlug) &&
        entry.allowed &&
        !bySlug.has(entry.serviceSlug)
      ) {
        const svc = PLATFORM_SERVICES.find((tool) => tool.slug === entry.serviceSlug);
        if (svc) {
          bySlug.set(entry.serviceSlug, svc);
        }
      }
    }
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

const sections = computed((): ToolsPageSection[] =>
  groupServicesForToolsPage(visibleTools.value).filter((section) => section.services.length > 0),
);

const hasAnyTools = computed(() => sections.value.length > 0);

const sectionIds = computed((): string[] => sections.value.map((section) => section.category));

function jumpToSection(id: string): void {
  if (!sectionIds.value.includes(id) && id !== "live-systems") return;
  void nextTick(() => {
    const el = document.getElementById(id);
    if (!el) return;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView?.({ behavior: reduce ? "auto" : "smooth", block: "start" });
    document.getElementById(`${id}-heading`)?.focus({ preventScroll: true });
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

watch(
  () => route.hash,
  (hash) => {
    const id = hashSectionId(hash);
    if (id) jumpToSection(id);
  },
);

function toolRoute(tool: PlatformService): string {
  if (isManagedSurface && tool.publicRoute) return tool.publicRoute;
  return resolveToolRoute(tool, can);
}

function sectionCount(section: ToolsPageSection): number {
  return section.services.length;
}

function onTileIntent(to: string): void {
  prefetchRoute(router, to);
}
</script>

<template>
  <PageShell
    title="tools & services"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }]"
    back-to="/"
    body-width="full"
    surface="editorial"
    visible-heading
    description="Interactive utilities and content showcases running on this FastAPI + Vue stack."
  >
    <div
      v-for="notice in activeNotices"
      :key="notice.key"
      class="mb-6 flex items-start gap-2 rounded-xl border border-outline-variant bg-surface-container-low px-4 py-2.5 text-sm text-on-surface-variant"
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

    <ListSkeleton
      v-if="isLoadingCatalog"
      :rows="3"
      label="Loading tools"
      row-class="h-16"
      gap-class="space-y-3"
    />

    <EmptyState v-else-if="!hasAnyTools" description="No tools available right now.">
      <template #action>
        <RouterLink
          to="/"
          class="inline-flex min-h-11 items-center rounded-lg bg-accent-coral px-4 text-sm font-semibold text-on-accent outline-none focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
          >back to portfolio</RouterLink
        >
      </template>
    </EmptyState>

    <div v-else class="space-y-8">
      <ToolsCatalogSection
        v-for="section in sections"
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
          @intent="onTileIntent"
        />
      </ToolsCatalogSection>

      <LiveEcosystemCard id="live-systems" hide-when-offline />
    </div>
  </PageShell>
</template>
