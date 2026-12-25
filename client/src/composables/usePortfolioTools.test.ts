import { beforeEach, describe, expect, it, vi } from "vitest";

import { clearCachedApi } from "@/composables/useCachedApi";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import type { PortfolioToolsResponse } from "@/types";

const mockGet = vi.fn();

vi.mock("@/composables/useApi", () => ({
  api: {
    get: (...args: unknown[]) => mockGet(...args),
  },
}));

describe("usePortfolioTools", () => {
  beforeEach(() => {
    clearCachedApi();
    mockGet.mockReset();
  });

  it("fails closed to resume when unconfigured or offline", async () => {
    const payload: PortfolioToolsResponse = {
      available: false,
      surface: "resume",
      tools: [],
    };
    mockGet.mockResolvedValueOnce({ data: payload });

    const state = usePortfolioTools();
    await state.load();

    expect(mockGet).toHaveBeenCalledWith("/status/portfolio-tools");
    expect(state.available.value).toBe(false);
    expect(state.surface.value).toBe("resume");
    expect(state.isToolEnabled("calculator")).toBe(false);
  });

  it("exposes enabled tool slugs only when surface is showcase", async () => {
    const payload: PortfolioToolsResponse = {
      available: true,
      surface: "showcase",
      tools: [
        {
          slug: "calculator",
          name: "Calculator",
          category: "utility",
          enabled: true,
          requires_auth: false,
        },
        {
          slug: "qr-generator",
          name: "QR Generator",
          category: "utility",
          enabled: false,
          requires_auth: false,
        },
      ],
    };
    mockGet.mockResolvedValueOnce({ data: payload });

    const state = usePortfolioTools();
    await state.load();

    expect(state.available.value).toBe(true);
    expect(state.surface.value).toBe("showcase");
    expect(state.isToolEnabled("calculator")).toBe(true);
    expect(state.isToolEnabled("qr-generator")).toBe(false);
  });

  it("keeps tools disabled when upstream surface is resume", async () => {
    const payload: PortfolioToolsResponse = {
      available: true,
      surface: "resume",
      tools: [
        {
          slug: "calculator",
          name: "Calculator",
          category: "utility",
          enabled: true,
          requires_auth: false,
        },
      ],
    };
    mockGet.mockResolvedValueOnce({ data: payload });

    const state = usePortfolioTools();
    await state.load();

    expect(state.available.value).toBe(true);
    expect(state.surface.value).toBe("resume");
    expect(state.enabledToolSlugs.value.size).toBe(0);
    expect(state.isToolEnabled("calculator")).toBe(false);
  });

  it("degrades cleanly on network failure", async () => {
    mockGet.mockRejectedValueOnce(new Error("network down"));

    const state = usePortfolioTools();
    await state.load();

    expect(state.available.value).toBe(false);
    expect(state.surface.value).toBe("resume");
    expect(state.tools.value).toEqual([]);
    expect(state.isToolEnabled("calculator")).toBe(false);
  });
});
