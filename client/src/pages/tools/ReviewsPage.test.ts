/**
 * @vitest-environment jsdom
 */
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ReviewsPage from "@/pages/tools/ReviewsPage.vue";

const { getMock, postMock, toastMock } = vi.hoisted(() => ({
  getMock: vi.fn(),
  postMock: vi.fn(),
  toastMock: vi.fn(),
}));

vi.mock("@/composables/useApi", () => ({
  api: { get: getMock, post: postMock },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: toastMock }),
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: { template: "<div><slot /></div>" },
}));

const samplePublicResponse = {
  items: [
    {
      id: -1,
      author_name: "Elena K.",
      theme: "Backend Architecture",
      message: "Clean FastAPI and Vue separation.",
      rating: 5,
      created_at: "2026-12-01T10:00:00Z",
    },
  ],
  total: 1,
  average_rating: 5.0,
  preloaded: true,
};

describe("ReviewsPage", () => {
  beforeEach(() => {
    getMock.mockReset();
    postMock.mockReset();
    toastMock.mockReset();
    getMock.mockResolvedValue({ data: samplePublicResponse });
    postMock.mockResolvedValue({ data: { id: 99 } });
  });

  afterEach(() => {
    vi.clearAllMocks();
  });

  it("loads and renders preloaded public reviews and average rating", async () => {
    const wrapper = mount(ReviewsPage);
    await flushPromises();

    expect(getMock).toHaveBeenCalledWith("/feedback/public");
    expect(wrapper.text()).toContain("5.0");
    expect(wrapper.text()).toContain("Elena K.");
    expect(wrapper.text()).toContain("Backend Architecture");
    expect(wrapper.text()).toContain("Clean FastAPI and Vue separation.");
  });

  it("submits a new review with rating and shows moderated confirmation", async () => {
    const wrapper = mount(ReviewsPage);
    await flushPromises();

    await wrapper.get('button[aria-label="4 stars"]').trigger("click");
    await wrapper.get("#review-name").setValue("Samira");
    await wrapper.get("#review-email").setValue("samira@example.com");
    await wrapper.get("#review-theme").setValue("Developer Utilities");
    await wrapper.get("#review-message").setValue("Really crisp QR and password tools.");

    await wrapper.get("form").trigger("submit.prevent");
    await flushPromises();

    expect(postMock).toHaveBeenCalledWith("/feedback", {
      author_name: "Samira",
      email: "samira@example.com",
      theme: "Developer Utilities",
      message: "Really crisp QR and password tools.",
      rating: 4,
    });
    expect(wrapper.text()).toContain("Gleb has been notified");
  });
});
