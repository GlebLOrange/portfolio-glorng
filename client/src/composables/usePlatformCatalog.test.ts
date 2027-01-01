import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "@/composables/useApi";
import {
  clearPlatformCatalog,
  mapApiPlatformService,
  usePlatformCatalog,
} from "@/composables/usePlatformCatalog";

vi.mock("@/composables/useApi", () => ({
  api: {
    get: vi.fn(),
  },
}));

const base = {
  slug: "news",
  name: "manage news",
  category: "content",
  category_label: "content",
  description: "Curated news digest",
  api_prefix: "/tools/news",
  icon: "news",
  capabilities: ["read", "write"],
  external: false,
};

const catalogPayload = {
  services: [
    {
      ...base,
      admin_route: "/admin/news",
    },
  ],
};

describe("mapApiPlatformService", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
  });

  it("keeps relative admin routes", () => {
    const mapped = mapApiPlatformService({ ...base, admin_route: "/admin/news" });
    expect(mapped?.adminRoute).toBe("/admin/news");
  });

  it("keeps https external admin routes", () => {
    const mapped = mapApiPlatformService({
      ...base,
      slug: "docs",
      admin_route: "https://example.com/docs",
      external: true,
    });
    expect(mapped?.adminRoute).toBe("https://example.com/docs");
  });

  it("drops services with javascript admin routes", () => {
    expect(mapApiPlatformService({ ...base, admin_route: "javascript:alert(1)" })).toBeNull();
  });

  it("drops services with protocol-relative admin routes", () => {
    expect(mapApiPlatformService({ ...base, admin_route: "//evil.example/x" })).toBeNull();
  });

  it("clears unsafe public_route without dropping the service", () => {
    const mapped = mapApiPlatformService({
      ...base,
      admin_route: "/reviews",
      public_route: "javascript:alert(1)",
    });
    expect(mapped?.adminRoute).toBe("/reviews");
    expect(mapped?.publicRoute).toBeUndefined();
  });

  it("keeps safe public_route", () => {
    const mapped = mapApiPlatformService({
      ...base,
      admin_route: "/weather",
      public_route: "/weather",
    });
    expect(mapped?.publicRoute).toBe("/weather");
  });
});

describe("usePlatformCatalog cache", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    clearPlatformCatalog();
  });

  it("clearPlatformCatalog resets loaded so the next load refetches", async () => {
    vi.mocked(api.get).mockResolvedValue({ data: catalogPayload });

    const first = usePlatformCatalog();
    await first.load();
    expect(api.get).toHaveBeenCalledTimes(1);

    await first.load();
    expect(api.get).toHaveBeenCalledTimes(1);

    clearPlatformCatalog();

    const second = usePlatformCatalog();
    await second.load();
    expect(api.get).toHaveBeenCalledTimes(2);
  });

  it("falls back to static catalog when the API fails", async () => {
    vi.mocked(api.get).mockRejectedValue(new Error("network"));

    const catalog = usePlatformCatalog();
    await catalog.load();

    expect(catalog.services.value.some((s) => s.slug === "news")).toBe(true);
    expect(catalog.services.value.some((s) => s.slug === "calculator")).toBe(true);
  });
});
