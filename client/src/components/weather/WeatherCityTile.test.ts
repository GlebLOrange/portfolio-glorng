import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

import WeatherCityTile from "@/components/weather/WeatherCityTile.vue";

vi.mock("@/components/weather/WeatherSummaryContent.vue", () => ({
  default: {
    name: "WeatherSummaryContent",
    props: ["query", "interactive"],
    template: '<div data-testid="summary" :data-interactive="interactive" :data-query="query" />',
  },
}));

describe("WeatherCityTile", () => {
  it("emits remove from the close control above the select button", async () => {
    const wrapper = mount(WeatherCityTile, {
      props: { query: "Paris", removable: true, canSetDefault: true },
    });

    const close = wrapper.get('button[aria-label="remove Paris"]');
    expect(close.attributes("disabled")).toBeUndefined();

    await close.trigger("click");
    expect(wrapper.emitted("remove")).toHaveLength(1);
    expect(wrapper.emitted("select")).toBeUndefined();
  });

  it("keeps remove disabled for the default city", () => {
    const wrapper = mount(WeatherCityTile, {
      props: { query: "Wroclaw", removable: false, isDefault: true },
    });

    const close = wrapper.get('button[aria-label="default location Wroclaw cannot be removed"]');
    expect(close.attributes("disabled")).toBeDefined();
  });

  it("emits pin for a guest city that is not default", async () => {
    const wrapper = mount(WeatherCityTile, {
      props: { query: "Paris", canSetDefault: true, isDefault: false },
    });

    const pin = wrapper.get('button[aria-label="set Paris as default location"]');
    await pin.trigger("click");
    expect(wrapper.emitted("pin")).toHaveLength(1);
    expect(wrapper.emitted("select")).toBeUndefined();
  });

  it("marks the active city with selected chrome and a non-interactive summary", () => {
    const wrapper = mount(WeatherCityTile, {
      props: { query: "Wroclaw", active: true },
    });

    const select = wrapper.get('button[aria-label="Wroclaw (active city)"]');
    expect(select.attributes("aria-current")).toBe("true");
    expect(select.attributes("aria-selected")).toBe("true");
    expect(wrapper.get(".page-weather-tile-card").classes()).toContain("border-accent-coral");
    expect(wrapper.get('[data-testid="summary"]').attributes("data-interactive")).toBe("false");
  });
});
