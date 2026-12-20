/**
 * @vitest-environment jsdom
 */
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import FeedbackPage from "@/pages/admin/tools/FeedbackPage.vue";

const { getMock, patchMock, toastMock, pushMock } = vi.hoisted(() => ({
  getMock: vi.fn(),
  patchMock: vi.fn(),
  toastMock: vi.fn(),
  pushMock: vi.fn(),
}));

vi.mock("@/composables/useApi", () => ({
  api: { get: getMock, patch: patchMock },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: toastMock }),
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: pushMock }),
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: {
    template: "<div><slot /><slot name='footer' /></div>",
  },
}));

const sampleItem = {
  id: 7,
  email: "visitor@example.com",
  theme: "Work Inquiry",
  message: "Hello from Acme",
  status: "unread",
  created_at: "2026-12-01T12:00:00Z",
};

describe("FeedbackPage", () => {
  beforeEach(() => {
    getMock.mockReset();
    patchMock.mockReset();
    toastMock.mockReset();
    pushMock.mockReset();
    getMock.mockResolvedValue({
      data: {
        items: [sampleItem],
        total: 1,
        pages: 1,
        page: 1,
        per_page: 25,
      },
    });
    patchMock.mockResolvedValue({ data: { ...sampleItem, status: "read" } });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("keeps the row after a status change on the All view", async () => {
    const wrapper = mount(FeedbackPage);
    await flushPromises();

    expect(wrapper.text()).toContain("visitor@example.com");
    expect(wrapper.text()).toContain("Work Inquiry");

    const markRead = wrapper.get('button[aria-label="mark as read"]');
    await markRead.trigger("click");
    await flushPromises();

    expect(patchMock).toHaveBeenCalledWith("/feedback/7/status", { status: "read" });
    expect(wrapper.text()).toContain("visitor@example.com");
    expect(wrapper.text()).toContain("Work Inquiry");
    expect(wrapper.text()).toContain("read");
    expect(wrapper.text()).not.toContain("no feedback messages");
  });
});
