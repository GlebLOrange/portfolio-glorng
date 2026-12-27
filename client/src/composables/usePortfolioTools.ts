import { computed, ref } from "vue";

import { useCachedApi } from "@/composables/useCachedApi";
import type { PortfolioSurfaceMode, PortfolioToolItem, PortfolioToolsResponse } from "@/types";
import { isResumeSurface } from "@/utils/publicSurface";

const PORTFOLIO_TOOLS_TTL_MS = 30_000;

const sharedData = ref<PortfolioToolsResponse | null>(null);
const sharedLoading = ref(false);
const sharedFailed = ref(false);

/** Reset shared reactive state between unit tests. */
export function resetPortfolioToolsState(): void {
  sharedData.value = null;
  sharedLoading.value = false;
  sharedFailed.value = false;
}

/**
 * Consumes sanitized demo-tool visibility from GET /api/status/portfolio-tools
 * (proxied from swarm-board's GET /api/public/portfolio-tools).
 *
 * Fails closed to surface="resume" and zero enabled tools whenever the endpoint
 * is unconfigured, unreachable, or locked by a VITE_PUBLIC_SURFACE=resume build.
 */
export function usePortfolioTools() {
  const { data: cachedData, fetch: fetchTools } = useCachedApi<PortfolioToolsResponse>(
    "/status/portfolio-tools",
    PORTFOLIO_TOOLS_TTL_MS,
  );

  const available = computed(() => !sharedFailed.value && sharedData.value?.available === true);

  const surface = computed<PortfolioSurfaceMode>(() => {
    if (isResumeSurface || !available.value) {
      return "resume";
    }
    return sharedData.value?.surface === "showcase" ? "showcase" : "resume";
  });

  const tools = computed<PortfolioToolItem[]>(() =>
    available.value ? (sharedData.value?.tools ?? []) : [],
  );

  const enabledToolSlugs = computed<ReadonlySet<string>>(() => {
    if (surface.value !== "showcase") {
      return new Set<string>();
    }
    return new Set(tools.value.filter((tool) => tool.enabled).map((tool) => tool.slug));
  });

  const hasEnabledTools = computed(() => enabledToolSlugs.value.size > 0);

  const hasAuthGatedTools = computed(
    () =>
      surface.value === "showcase" &&
      tools.value.some((tool) => tool.enabled && tool.requires_auth),
  );

  function isToolEnabled(slug: string): boolean {
    return enabledToolSlugs.value.has(slug);
  }

  async function load(): Promise<void> {
    if (isResumeSurface) {
      sharedLoading.value = false;
      return;
    }
    sharedLoading.value = true;
    sharedFailed.value = false;
    try {
      await fetchTools();
      sharedData.value = cachedData.value;
    } catch {
      sharedData.value = null;
      sharedFailed.value = true;
    } finally {
      sharedLoading.value = false;
    }
  }

  return {
    data: sharedData,
    loading: sharedLoading,
    available,
    surface,
    tools,
    enabledToolSlugs,
    hasEnabledTools,
    hasAuthGatedTools,
    isToolEnabled,
    load,
  };
}
