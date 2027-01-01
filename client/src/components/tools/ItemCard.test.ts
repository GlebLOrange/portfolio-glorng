import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import ItemCard from "@/components/tools/ItemCard.vue";

describe("ItemCard", () => {
  it("renders the title and default slot", () => {
    const wrapper = mount(ItemCard, {
      props: { title: "calculator" },
      slots: { default: "keypad" },
    });

    expect(wrapper.get("h2").text()).toBe("calculator");
    expect(wrapper.text()).toContain("keypad");
  });

  it("sizes a standalone tool card", () => {
    const wrapper = mount(ItemCard, {
      props: { size: "sm" },
      slots: { default: "keypad" },
    });

    expect(wrapper.classes()).toEqual(
      expect.arrayContaining(["max-w-sm", "border-outline-variant"]),
    );
  });
});
