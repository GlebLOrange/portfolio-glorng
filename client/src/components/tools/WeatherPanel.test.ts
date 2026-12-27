import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";

import WeatherPanel from "@/components/tools/WeatherPanel.vue";

const mockAddLocation = vi.fn(async (_query: string) => {});
const mockRemoveLocation = vi.fn(async (_id: number | string) => {});
const mockSetGuestDefault = vi.fn();
const mockSetActive = vi.fn();

vi.mock("@/composables/useWeatherLocations", () => ({
  useWeatherLocations: () => ({
    locations: ref([{ id: "1", query: "Wroclaw", is_default: true }]),
    loading: ref(false),
    seeding: ref(false),
    isAuthenticated: computed(() => false),
    isDefaultLocation: (loc: { is_default?: boolean }) => Boolean(loc.is_default),
    addLocation: mockAddLocation,
    removeLocation: mockRemoveLocation,
    setGuestDefaultByQuery: mockSetGuestDefault,
    canAddLocation: computed(() => true),
  }),
}));

vi.mock("@/composables/useActiveWeatherQuery", () => ({
  useActiveWeatherQuery: () => ({
    activeQuery: ref("Wroclaw"),
    setActiveQuery: mockSetActive,
  }),
}));

vi.mock("@/components/weather/WeatherPinnedCitiesRow.vue", () => ({
  default: {
    name: "WeatherPinnedCitiesRow",
    props: ["locations", "activeQuery", "unit"],
    template: '<div data-testid="pinned-row" :data-unit="unit" />',
  },
}));

describe("WeatherPanel", () => {
  beforeEach(() => {
    window.localStorage.clear();
    mockAddLocation.mockReset();
  });

  it("toggles between Celsius and Fahrenheit and passes unit to the city grid", async () => {
    const wrapper = mount(WeatherPanel);

    expect(wrapper.get('[data-testid="pinned-row"]').attributes("data-unit")).toBe("C");
    const unitButtons = wrapper.get('[aria-label="temperature unit"]').findAll("button");
    const fBtn = unitButtons.find((btn) => btn.text().trim() === "°F");
    expect(fBtn).toBeTruthy();

    await fBtn!.trigger("click");
    expect(wrapper.get('[data-testid="pinned-row"]').attributes("data-unit")).toBe("F");
    expect(fBtn!.attributes("aria-pressed")).toBe("true");
  });

  it("accepts 2-character city queries in the add-location form", async () => {
    const wrapper = mount(WeatherPanel);

    const input = wrapper.get("#weather-city");
    await input.setValue("LA");
    await wrapper.get("form").trigger("submit");
    await flushPromises();

    expect(mockAddLocation).toHaveBeenCalledWith("LA");
  });
});
