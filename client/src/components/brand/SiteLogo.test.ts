import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import SiteLogo from "@/components/brand/SiteLogo.vue";

describe("SiteLogo", () => {
  it("renders an inline aria-hidden SVG with two theme-token-bound paths", () => {
    const wrapper = mount(SiteLogo);

    expect(wrapper.find("img").exists()).toBe(false);
    const svg = wrapper.get("svg");
    expect(svg.attributes("aria-hidden")).toBe("true");
    expect(svg.attributes("viewBox")).toBe("0 0 100 100");
    expect(svg.attributes("width")).toBe("100");
    expect(svg.attributes("height")).toBe("100");
    expect(svg.classes()).toContain("text-surface-light");

    const paths = svg.findAll("path");
    expect(paths).toHaveLength(2);
    expect(paths[0].attributes("fill")).toBe("currentColor");
    expect(paths[1].attributes("fill")).toBe("var(--color-tertiary)");
  });

  it("preserves variant, className, and priority props without rendering raster images", () => {
    const wrapper = mount(SiteLogo, {
      props: { variant: "full", className: "h-7 w-7", priority: true },
    });

    const svg = wrapper.get("svg");
    expect(wrapper.find("img").exists()).toBe(false);
    expect(svg.classes()).toContain("h-7");
    expect(svg.classes()).toContain("w-7");
    expect(svg.classes()).toContain("aspect-square");
  });
});
