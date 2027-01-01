import { describe, expect, it } from "vitest";

import { PLATFORM_SERVICES, publicToolsAsServices } from "@/platform/services";
import {
  groupServicesForToolsPage,
  toolsPageChipForSlug,
  toolsPageGroupForSlug,
} from "@/utils/toolsPageGroups";

describe("toolsPageGroups", () => {
  it("maps public slugs into utilities then content in rollout priority order", () => {
    const sections = groupServicesForToolsPage(publicToolsAsServices());
    expect(sections.map((s) => s.category)).toEqual(["utils", "content"]);
    expect(sections.map((s) => s.label)).toEqual(["utilities", "content"]);
    expect(sections[0]?.services.map((t) => t.slug)).toEqual([
      "calculator",
      "password-generator",
      "qr-generator",
      "weather",
      "url-shortener",
    ]);
    expect(sections[1]?.services.map((t) => t.slug)).toEqual(["reviews"]);
  });

  it("places admin hub tools into utils / content / server", () => {
    const hub = PLATFORM_SERVICES.filter((tool) =>
      ["news", "news-sources", "feedback", "audit"].includes(tool.slug),
    );
    const sections = groupServicesForToolsPage([...publicToolsAsServices(), ...hub]);
    expect(sections.map((s) => s.category)).toEqual(["utils", "content", "server"]);
    expect(sections.find((s) => s.category === "utils")?.services.map((t) => t.slug)).toEqual([
      "calculator",
      "password-generator",
      "qr-generator",
      "weather",
      "url-shortener",
    ]);
    expect(sections.find((s) => s.category === "content")?.services.map((t) => t.slug)).toEqual([
      "news",
      "reviews",
      "news-sources",
    ]);
    expect(sections.find((s) => s.category === "server")?.services.map((t) => t.slug)).toEqual([
      "feedback",
      "audit",
    ]);
    expect(PLATFORM_SERVICES.find((t) => t.slug === "weather")?.category).toBe("utilities");
  });

  it("dedupes by slug when the same tool appears twice", () => {
    const weather = PLATFORM_SERVICES.find((t) => t.slug === "weather")!;
    const sections = groupServicesForToolsPage([weather, weather]);
    expect(sections[0]?.services).toHaveLength(1);
  });

  it("leaves public tools unbadged", () => {
    expect(toolsPageChipForSlug("weather")).toBeUndefined();
    expect(toolsPageChipForSlug("calculator")).toBeUndefined();
    expect(toolsPageChipForSlug("url-shortener")).toBeUndefined();
    expect(toolsPageChipForSlug("news")).toBeUndefined();
    expect(toolsPageGroupForSlug("feedback")).toBe("server");
  });
});
