import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import Spoiler from "@/components/ui/Spoiler.vue";

describe("Spoiler", () => {
  it("styles a mounted closed Spoiler root for full width", () => {
    const wrapper = mount(Spoiler, {
      props: { label: "problem & approach" },
      slots: { default: "Hidden details" },
    });

    const root = wrapper.get("details");
    expect(root.attributes("open")).toBeUndefined();
    expect(root.classes()).toContain("w-full");
    expect(root.classes()).not.toContain("w-max");

    wrapper.unmount();
  });
});
