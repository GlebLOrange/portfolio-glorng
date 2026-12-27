import { describe, expect, it } from "vitest";

import {
  PLATFORM_SERVICES,
  publicToolsAsServices,
  TOOLS_PAGE_EXTRA_SLUGS,
} from "@/platform/services";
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
    expect(sections[1]?.services.map((t) => t.slug)).toEqual(["recipes", "reviews"]);
  });

  it("places extras and admin hub tools into utils / content / server", () => {
    const extras = PLATFORM_SERVICES.filter((tool) => TOOLS_PAGE_EXTRA_SLUGS.has(tool.slug));
    const hub = PLATFORM_SERVICES.filter((tool) =>
      ["email", "ai-chat", "health-checker", "news", "news-sources", "feedback", "audit"].includes(
        tool.slug,
      ),
    );
    const sections = groupServicesForToolsPage([...publicToolsAsServices(), ...extras, ...hub]);
    expect(sections.map((s) => s.category)).toEqual(["utils", "content", "server"]);
    expect(sections.find((s) => s.category === "utils")?.services.map((t) => t.slug)).toEqual([
      "calculator",
      "password-generator",
      "qr-generator",
      "weather",
      "url-shortener",
      "file-share",
      "data-extract",
      "email",
      "ai-chat",
    ]);
    expect(sections.find((s) => s.category === "content")?.services.map((t) => t.slug)).toEqual([
      "recipes",
      "news",
      "reviews",
      "expenses",
      "news-sources",
    ]);
    expect(sections.find((s) => s.category === "server")?.services.map((t) => t.slug)).toEqual([
      "health-checker",
      "feedback",
      "audit",
    ]);
    expect(PLATFORM_SERVICES.find((t) => t.slug === "expenses")?.category).toBe("productivity");
    expect(PLATFORM_SERVICES.find((t) => t.slug === "weather")?.category).toBe("utilities");
  });

  it("dedupes by slug when the same tool appears twice", () => {
    const weather = PLATFORM_SERVICES.find((t) => t.slug === "weather")!;
    const sections = groupServicesForToolsPage([weather, weather]);
    expect(sections[0]?.services).toHaveLength(1);
  });

  it("marks private capability extras with yours and leaves public tools unbadged", () => {
    expect(toolsPageChipForSlug("weather")).toBeUndefined();
    expect(toolsPageChipForSlug("calculator")).toBeUndefined();
    expect(toolsPageChipForSlug("recipes")).toBeUndefined();
    expect(toolsPageChipForSlug("url-shortener")).toBeUndefined();
    expect(toolsPageChipForSlug("news")).toBeUndefined();
    expect(toolsPageChipForSlug("expenses")).toBe("yours");
    expect(toolsPageChipForSlug("file-share")).toBe("yours");
    expect(toolsPageChipForSlug("data-extract")).toBe("yours");
    expect(toolsPageGroupForSlug("file-share")).toBe("utils");
    expect(toolsPageGroupForSlug("email")).toBe("utils");
    expect(toolsPageGroupForSlug("health-checker")).toBe("server");
    expect(toolsPageGroupForSlug("feedback")).toBe("server");
  });
});
