import { mount } from "@vue/test-utils";
import { nextTick } from "vue";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "@/composables/useApi";
import PasswordGeneratorTool from "@/pages/tools/PasswordGeneratorTool.vue";

vi.mock("@/composables/useApi", () => ({
  api: {
    post: vi.fn().mockResolvedValue({ data: { password: "generated_test_pass_123!" } }),
  },
}));

// PageShell renders PinnedToolsRow/BackLink, which need router context. The
// RouterLink stub must expose slot props because BackLink destructures them.
vi.mock("vue-router", () => ({
  useRoute: () => ({ name: null }),
}));

const routerLinkStub = {
  name: "RouterLink",
  props: ["to"],
  setup() {
    return { href: "/", navigate: () => {}, isActive: false };
  },
  template: '<a :href="href"><slot :href="href" :navigate="navigate" :isActive="isActive" /></a>',
};

const mountOptions = {
  global: { stubs: { RouterLink: routerLinkStub } },
};

describe("PasswordGeneratorTool", () => {
  beforeEach(() => {
    vi.mocked(api.post).mockClear();
  });

  it("renders length input with visible label, charset chips, and generate button", () => {
    const wrapper = mount(PasswordGeneratorTool, mountOptions);

    const form = wrapper.find("form");
    expect(form.exists()).toBe(true);

    const lengthInput = wrapper.findAllComponents({ name: "BaseInput" })[0];
    expect(lengthInput?.exists()).toBe(true);
    expect(lengthInput?.props("label")).toBe("length (12–128)");
    expect(lengthInput?.props("prefix")).toBeUndefined();

    const charsetFieldset = wrapper.get("fieldset");
    expect(charsetFieldset.get("legend").text()).toBe("character sets");
    expect(charsetFieldset.findAll("button[aria-pressed]").length).toBeGreaterThanOrEqual(4);

    const generateBtn = form.find('button[type="submit"]');
    expect(generateBtn.exists()).toBe(true);
    expect(generateBtn.text()).toContain("generate");
  });

  it("auto-generates a visible password on mount", async () => {
    const wrapper = mount(PasswordGeneratorTool, mountOptions);

    await vi.waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
    await vi.waitFor(() =>
      expect(wrapper.findAllComponents({ name: "BaseInput" })).toHaveLength(2),
    );

    const passwordInput = wrapper.findAllComponents({ name: "BaseInput" })[1];
    expect(passwordInput?.props("label")).toBe("generated password");
    expect(String(passwordInput?.props("modelValue") ?? "")).toBe("generated_test_pass_123!");
    expect(wrapper.find('[role="status"]').exists()).toBe(false);
  });

  it("regenerates from the output-bar refresh control", async () => {
    const wrapper = mount(PasswordGeneratorTool, mountOptions);

    await vi.waitFor(() =>
      expect(wrapper.findAllComponents({ name: "BaseInput" })).toHaveLength(2),
    );
    vi.mocked(api.post).mockClear();

    const regenerate = wrapper.get('button[aria-label="regenerate password"]');
    await regenerate.trigger("click");
    await vi.waitFor(() => expect(api.post).toHaveBeenCalledTimes(1));
  });

  it("toggles character sets without a dropdown", async () => {
    const wrapper = mount(PasswordGeneratorTool, mountOptions);

    await vi.waitFor(() =>
      expect(wrapper.findAllComponents({ name: "BaseInput" })).toHaveLength(2),
    );

    const upper = wrapper
      .findAll("button[aria-pressed]")
      .find((btn) => btn.attributes("aria-label") === "uppercase (A-Z)");
    expect(upper).toBeTruthy();
    expect(upper!.attributes("aria-pressed")).toBe("true");
    await upper!.trigger("click");
    await nextTick();
    expect(upper!.attributes("aria-pressed")).toBe("false");
  });

  it("forgets generated password on field clear without resetting charset chips", async () => {
    const wrapper = mount(PasswordGeneratorTool, {
      ...mountOptions,
      attachTo: document.body,
    });

    await vi.waitFor(() =>
      expect(wrapper.findAllComponents({ name: "BaseInput" })).toHaveLength(2),
    );

    const upper = wrapper
      .findAll("button[aria-pressed]")
      .find((btn) => btn.attributes("aria-label") === "uppercase (A-Z)");
    await upper!.trigger("click");
    await nextTick();
    expect(upper!.attributes("aria-pressed")).toBe("false");

    const clearButton = wrapper.get('button[aria-label="clear"]');
    await clearButton.trigger("click");
    await nextTick();

    expect(wrapper.findAllComponents({ name: "BaseInput" })).toHaveLength(1);

    const upperAfter = wrapper
      .findAll("button[aria-pressed]")
      .find((btn) => btn.attributes("aria-label") === "uppercase (A-Z)");
    expect(upperAfter?.attributes("aria-pressed")).toBe("false");

    wrapper.unmount();
  });
});
