import { computed, ref } from "vue";

import { useCachedApi } from "@/composables/useCachedApi";
import type { PortfolioSurfaceMode, PortfolioToolItem, PortfolioToolsResponse } from "@/types";
import { isResumeSurface } from "@/utils/publicSurface";

const PORTFOLIO_TOOLS_TTL_MS = 30_000;

/**
 * Consumes sanitized demo-tool visibility from GET /api/status/portfolio-tools
 * (proxied from swarm-board's GET /api/public/portfolio-tools).
 *
 * Fails closed to surface="resume" and zero enabled tools whenever the endpoint
 * is unconfigured, unreachable, or locked by a VITE_PUBLIC_SURFACE=resume build.
 */
export function usePortfolioTools() {
  const {
    data,
    loading,
    fetch: fetchTools,
  } = useCachedApi<PortfolioToolsResponse>("/status/portfolio-tools", PORTFOLIO_TOOLS_TTL_MS);
  const failed = ref(false);

  const available = computed(() => !failed.value && data.value?.available === true);

  const surface = computed<PortfolioSurfaceMode>(() => {
    if (isResumeSurface || !available.value) {
      return "resume";
    }
    return data.value?.surface === "showcase" ? "showcase" : "resume";
  });

  const tools = computed<PortfolioToolItem[]>(() =>
    available.value ? (data.value?.tools ?? []) : [],
  );

  const enabledToolSlugs = computed<ReadonlySet<string>>(() => {
    if (surface.value !== "showcase") {
      return new Set<string>();
    }
    return new Set(tools.value.filter((tool) => tool.enabled).map((tool) => tool.slug));
  });

  function isToolEnabled(slug: string): boolean {
    return enabledToolSlugs.value.has(slug);
  }

  async function load(): Promise<void> {
    if (isResumeSurface) {
      loading.value = false;
      return;
    }
    failed.value = false;
    try {
      await fetchTools();
    } catch {
      failed.value = true;
    }
  }

  return {
    data,
    loading,
    available,
    surface,
    tools,
    enabledToolSlugs,
    isToolEnabled,
    load,
  };
}
