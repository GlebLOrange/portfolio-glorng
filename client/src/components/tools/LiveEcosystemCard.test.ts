import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import LiveEcosystemCard from "@/components/tools/LiveEcosystemCard.vue";
import { clearCachedApi } from "@/composables/useCachedApi";
import type { EcosystemStatusResponse } from "@/types";

const mockGet = vi.fn();

vi.mock("@/composables/useApi", () => ({
  api: {
    get: (...args: unknown[]) => mockGet(...args),
  },
}));

const routerLinkStub = {
  name: "RouterLink",
  props: ["to"],
  template: '<a :href="to"><slot /></a>',
};

function onlinePayload(): EcosystemStatusResponse {
  return {
    available: true,
    at: "2026-12-21T12:00:00Z",
    service_count: 2,
    counts: { up: 1, down: 1, unknown: 0, syncing: 0, error: 0 },
    services: [
      {
        id: "portfolio-glorng",
        name: "Portfolio",
        desired: "running",
        probe: "up",
        sync: "synced",
      },
      { id: "video-cdn", name: "Video CDN", desired: "running", probe: "down", sync: "syncing" },
    ],
  };
}

describe("LiveEcosystemCard", () => {
  beforeEach(() => {
    clearCachedApi();
    mockGet.mockReset();
  });

  it("renders sanitized service statuses when online", async () => {
    mockGet.mockResolvedValueOnce({ data: onlinePayload() });

    const wrapper = mount(LiveEcosystemCard, {
      global: { stubs: { RouterLink: routerLinkStub } },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("1/2 up");
    expect(wrapper.text()).toContain("Portfolio");
    expect(wrapper.text()).toContain("Video CDN");
    expect(wrapper.text()).toContain("syncing");
  });

  it("degrades calmly when backend reports available=false", async () => {
    mockGet.mockResolvedValueOnce({
      data: {
        available: false,
        at: null,
        service_count: 0,
        counts: { up: 0, down: 0, unknown: 0, syncing: 0, error: 0 },
        services: [],
      } satisfies EcosystemStatusResponse,
    });

    const wrapper = mount(LiveEcosystemCard, {
      global: { stubs: { RouterLink: routerLinkStub } },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("live telemetry offline in this environment.");
    expect(wrapper.find("ul").exists()).toBe(false);
  });

  it("hides completely when offline and hideWhenOffline is set", async () => {
    mockGet.mockResolvedValueOnce({
      data: {
        available: false,
        at: null,
        service_count: 0,
        counts: { up: 0, down: 0, unknown: 0, syncing: 0, error: 0 },
        services: [],
      } satisfies EcosystemStatusResponse,
    });

    const wrapper = mount(LiveEcosystemCard, {
      props: { hideWhenOffline: true },
      global: { stubs: { RouterLink: routerLinkStub } },
    });
    await flushPromises();

    expect(wrapper.find('[data-testid="ecosystem-card"]').exists()).toBe(false);
  });

  it("renders compact strip only when online", async () => {
    mockGet.mockResolvedValueOnce({ data: onlinePayload() });

    const online = mount(LiveEcosystemCard, {
      props: { compact: true },
      global: { stubs: { RouterLink: routerLinkStub } },
    });
    await flushPromises();

    expect(online.find('[data-testid="ecosystem-strip"]').exists()).toBe(true);
    expect(online.find('a[href="/tools#live-systems"]').exists()).toBe(true);
    expect(online.text()).toContain("1/2 live systems up");

    clearCachedApi();
    mockGet.mockRejectedValueOnce(new Error("network down"));

    const offline = mount(LiveEcosystemCard, {
      props: { compact: true },
      global: { stubs: { RouterLink: routerLinkStub } },
    });
    await flushPromises();

    expect(offline.find('[data-testid="ecosystem-strip"]').exists()).toBe(false);
  });

  it("renders compact strip as non-clickable status pill on resume surface", async () => {
    vi.stubEnv("VITE_PUBLIC_SURFACE", "resume");
    vi.resetModules();
    try {
      mockGet.mockResolvedValueOnce({ data: onlinePayload() });
      const { default: ResumeLiveEcosystemCard } =
        await import("@/components/tools/LiveEcosystemCard.vue");
      const wrapper = mount(ResumeLiveEcosystemCard, {
        props: { compact: true },
        global: { stubs: { RouterLink: routerLinkStub } },
      });
      await flushPromises();

      const strip = wrapper.get('[data-testid="ecosystem-strip"]');
      expect(strip.element.tagName.toLowerCase()).toBe("span");
      expect(wrapper.find("a").exists()).toBe(false);
      expect(strip.text()).toContain("1/2 live systems up");
      expect(strip.text()).not.toContain("→");
    } finally {
      vi.unstubAllEnvs();
      vi.resetModules();
    }
  });
});
