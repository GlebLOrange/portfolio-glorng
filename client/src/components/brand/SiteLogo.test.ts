import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import SiteLogo from "@/components/brand/SiteLogo.vue";

describe("SiteLogo", () => {
  it("renders an aria-hidden ink monogram tile with a geometric G", () => {
    const wrapper = mount(SiteLogo);

    expect(wrapper.find("img").exists()).toBe(false);
    const tile = wrapper.get("span");
    expect(tile.attributes("aria-hidden")).toBe("true");
    expect(tile.classes()).toContain("bg-primary");
    expect(tile.classes()).toContain("text-on-primary");
    expect(tile.classes()).toContain("rounded-lg");

    const svg = wrapper.get("svg");
    expect(svg.attributes("viewBox")).toBe("0 0 24 24");
    expect(svg.findAll("path").length).toBeGreaterThanOrEqual(2);
  });

  it("preserves variant, className, and priority props without rendering raster images", () => {
    const wrapper = mount(SiteLogo, {
      props: { variant: "full", className: "h-7 w-7", priority: true },
    });

    const tile = wrapper.get("span");
    expect(wrapper.find("img").exists()).toBe(false);
    expect(tile.classes()).toContain("h-7");
    expect(tile.classes()).toContain("w-7");
    expect(tile.classes()).toContain("aspect-square");
  });
});
