import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import BaseSelect from "@/components/ui/BaseSelect.vue";

const options = {
  default: '<option value="en">English</option>',
};

describe("BaseSelect", () => {
  it("renders a visible notch label by default and omits hint chrome when no hint is provided", () => {
    const wrapper = mount(BaseSelect, {
      props: { id: "language", label: "Language" },
      slots: options,
    });

    expect(wrapper.get("select").attributes("id")).toBe("language");
    expect(wrapper.get("select").attributes("aria-describedby")).toBeUndefined();
    expect(wrapper.find('button[aria-label="help"]').exists()).toBe(false);
    expect(wrapper.get("label:not(.sr-only)").text()).toBe("Language");
    expect(wrapper.find("label.sr-only").exists()).toBe(false);
    expect(wrapper.classes()).toContain("pt-3");
    expect(wrapper.get(".left-\\[8px\\]").classes()).toContain("-translate-y-[calc(100%-4px)]");
  });

  it("renders the hint popover and describedby when a hint is provided", () => {
    const wrapper = mount(BaseSelect, {
      props: {
        id: "language",
        label: "Language",
        labelAlign: "start",
        hint: "used for article language",
      },
      slots: options,
    });

    const select = wrapper.get("select");
    expect(select.attributes("aria-describedby")).toBe("language-hint");
    expect(wrapper.get("#language-hint").text()).toBe("used for article language");
    expect(wrapper.get('button[aria-label="help"]').exists()).toBe(true);
    expect(wrapper.get("label:not(.sr-only)").text()).toBe("Language");
  });

  it("keeps the help affordance in the inline-end layout with sr-only label", () => {
    const wrapper = mount(BaseSelect, {
      props: {
        id: "language",
        label: "Language",
        labelAlign: "end",
        hint: "used for article language",
      },
      slots: options,
    });

    expect(wrapper.get("select").attributes("aria-describedby")).toBe("language-hint");
    expect(wrapper.get('button[aria-label="help"]').exists()).toBe(true);
    expect(wrapper.get("label.sr-only").text()).toBe("Language");
    expect(wrapper.find("label:not(.sr-only)").exists()).toBe(false);
  });

  it("keeps visible label and renders error below select", () => {
    const wrapper = mount(BaseSelect, {
      props: { id: "language", label: "Language", error: "Required" },
      slots: options,
    });

    expect(wrapper.get("label:not(.sr-only)").text()).toBe("Language");
    expect(wrapper.get("#language-error").text()).toBe("Required");
    expect(wrapper.get("select").attributes("aria-invalid")).toBe("true");
  });
});
