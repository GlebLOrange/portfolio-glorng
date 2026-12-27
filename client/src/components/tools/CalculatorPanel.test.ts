import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ref } from "vue";

import CalculatorPanel from "@/components/tools/CalculatorPanel.vue";
import { api } from "@/composables/useApi";

const mockCopy = vi.fn(async (_text: string) => true);

vi.mock("@/composables/useApi", () => ({
  api: {
    post: vi.fn(),
  },
}));

vi.mock("@/composables/useClipboard", () => ({
  useClipboard: () => ({ copy: mockCopy, copied: ref(false) }),
}));

describe("CalculatorPanel", () => {
  beforeEach(() => {
    mockCopy.mockReset();
    vi.mocked(api.post).mockReset();
  });

  it("accepts window keyboard input immediately and formats multiplication tape", async () => {
    vi.mocked(api.post).mockResolvedValueOnce({ data: { a: 6, b: 7, op: "*", result: 42 } });
    const wrapper = mount(CalculatorPanel, { attachTo: document.body });

    window.dispatchEvent(new KeyboardEvent("keydown", { key: "6" }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "*" }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "7" }));
    window.dispatchEvent(new KeyboardEvent("keydown", { key: "=" }));
    await flushPromises();

    expect(api.post).toHaveBeenCalledWith("/tools/calculator", { a: 6, b: 7, op: "*" });
    expect(wrapper.text()).toContain("6 × 7");
    expect(wrapper.text()).toContain("42");

    await wrapper.get('button[aria-label="copy result"]').trigger("click");
    expect(mockCopy).toHaveBeenCalledWith("42");

    wrapper.unmount();
  });

  it("ignores keyboard shortcuts when typing inside an input", async () => {
    const wrapper = mount(CalculatorPanel, { attachTo: document.body });
    const input = document.createElement("input");
    document.body.appendChild(input);

    const event = new KeyboardEvent("keydown", { key: "9", bubbles: true });
    input.dispatchEvent(event);
    await flushPromises();

    expect(wrapper.get('[role="status"]').text()).toContain("0");
    expect(wrapper.get('[role="status"]').text()).not.toContain("9");

    input.remove();
    wrapper.unmount();
  });
});
