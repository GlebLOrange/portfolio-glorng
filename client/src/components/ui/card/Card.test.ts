import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

import { Card, CardTitle } from "@/components/ui/card";

describe("Card", () => {
  it("renders default panel variant", () => {
    const wrapper = mount(Card, {
      slots: { default: "content" },
    });

    expect(wrapper.classes()).toEqual(
      expect.arrayContaining([
        "rounded-xl",
        "p-6",
        "bg-surface-container-low",
        "border-transparent",
      ]),
    );
    expect(wrapper.text()).toBe("content");
  });

  it("renders compact variant", () => {
    const wrapper = mount(Card, {
      props: { variant: "compact" },
    });

    expect(wrapper.classes()).toEqual(expect.arrayContaining(["p-4"]));
  });

  it("renders danger tint", () => {
    const wrapper = mount(Card, {
      props: { tint: "danger" },
    });

    expect(wrapper.classes()).toEqual(
      expect.arrayContaining(["border-status-error/60", "bg-status-error/10"]),
    );
  });

  it("applies explicit surface, padding, and bordered props", () => {
    const subtle = mount(Card, {
      props: { surface: "subtle", padding: "none", bordered: true },
    });
    expect(subtle.classes()).toEqual(
      expect.arrayContaining(["bg-surface-container", "p-0", "border-outline-variant"]),
    );

    const flat = mount(Card, {
      props: { surface: "flat", padding: "dense" },
    });
    expect(flat.classes()).toEqual(expect.arrayContaining(["bg-transparent", "px-3", "py-2"]));
    expect(flat.classes()).toContain("border-transparent");

    const card = mount(Card, {
      props: { surface: "card", padding: "compact", bordered: true },
    });
    expect(card.classes()).toEqual(
      expect.arrayContaining(["bg-surface-container-low", "p-4", "border-outline-variant"]),
    );
  });

  it("renders hoverable interactive button", () => {
    const wrapper = mount(Card, {
      props: {
        as: "button",
        hoverable: true,
        interactive: true,
        variant: "compact",
      },
      attrs: { type: "button" },
    });

    expect(wrapper.element.tagName).toBe("BUTTON");
    expect(wrapper.classes()).toEqual(
      expect.arrayContaining(["hover:border-accent-coral", "focus-visible:ring-accent-coral/50"]),
    );
  });

  it("adds keyboard semantics for interactive non-button cards", async () => {
    const onClick = vi.fn();
    const wrapper = mount(Card, {
      props: { interactive: true, variant: "compact" },
      attrs: { onClick },
    });

    expect(wrapper.attributes("role")).toBe("button");
    expect(wrapper.attributes("tabindex")).toBe("0");

    await wrapper.trigger("keydown", { key: "Enter" });
    expect(onClick).toHaveBeenCalledTimes(1);

    await wrapper.trigger("keydown", { key: " " });
    expect(onClick).toHaveBeenCalledTimes(2);
  });
});

describe("CardTitle", () => {
  it("uses card-title utility", () => {
    const wrapper = mount(CardTitle, {
      slots: { default: "Profile" },
    });

    expect(wrapper.classes()).toContain("card-title");
    expect(wrapper.text()).toBe("Profile");
  });
});
