import { flushPromises, mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import UrlShortenerPanel from "@/components/tools/UrlShortenerPanel.vue";
import { GUEST_URL_SHORTENER_KEY } from "@/utils/guestUrlShortener";

const { apiGet, apiPost, apiDelete, copyMock, permissionsState } = vi.hoisted(() => ({
  apiGet: vi.fn(),
  apiPost: vi.fn(),
  apiDelete: vi.fn(),
  copyMock: vi.fn(),
  permissionsState: { read: false, write: false },
}));

vi.mock("@/composables/useApi", () => ({
  api: {
    get: (...args: unknown[]) => apiGet(...args),
    post: (...args: unknown[]) => apiPost(...args),
    delete: (...args: unknown[]) => apiDelete(...args),
  },
}));

vi.mock("@/composables/useClipboard", () => ({
  useClipboard: () => ({
    copied: { value: false },
    copy: (...args: unknown[]) => copyMock(...args),
  }),
}));

vi.mock("@/composables/usePermissions", () => ({
  usePermissions: () => ({
    can: (_resource: string, action: string) =>
      action === "read" ? permissionsState.read : permissionsState.write,
  }),
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: vi.fn() }),
}));

describe("UrlShortenerPanel", () => {
  beforeEach(() => {
    localStorage.clear();
    apiGet.mockReset();
    apiPost.mockReset();
    apiDelete.mockReset();
    copyMock.mockReset();
    permissionsState.read = false;
    permissionsState.write = false;
  });

  it("renders local preview framing for guests, hides clicks, and copies original URL", async () => {
    const wrapper = mount(UrlShortenerPanel);
    await flushPromises();

    expect(wrapper.get('[role="note"]').text()).toContain("Local preview");
    expect(wrapper.text()).toContain("saved in this browser");

    const input = wrapper.get('input[type="url"]');
    await input.setValue("https://example.com/demo");
    await wrapper.get("form").trigger("submit");
    await flushPromises();

    expect(apiPost).not.toHaveBeenCalled();

    const headers = wrapper.findAll("thead th").map((th) => th.text().trim());
    expect(headers).toEqual(["preview link", "actions"]);
    expect(wrapper.text()).toContain("local preview — no /s/ redirect");

    const copyButton = wrapper.get('button[aria-label="copy original URL"]');
    expect(copyButton.attributes("title")).toBe("copy original URL");
    await copyButton.trigger("click");
    expect(copyMock).toHaveBeenCalledWith("https://example.com/demo", "Copied original URL");
  });

  it("loads server links for signed-in users, hides clicks column, and copies short link", async () => {
    permissionsState.read = true;
    permissionsState.write = true;
    apiGet.mockResolvedValue({
      data: {
        items: [
          {
            id: 42,
            code: "Ab12Cd34",
            original_url: "https://example.com/live",
            title: "Example",
            clicks: 99,
            created_at: "2026-01-01T00:00:00.000Z",
          },
        ],
        total: 1,
        page: 1,
        per_page: 25,
        pages: 1,
      },
    });

    const wrapper = mount(UrlShortenerPanel);
    await flushPromises();

    expect(wrapper.find('[role="note"]').exists()).toBe(false);
    expect(apiGet).toHaveBeenCalledWith("/tools/url-shortener", {
      params: { page: 1, per_page: 25 },
    });

    const headers = wrapper.findAll("thead th").map((th) => th.text().trim());
    expect(headers).toEqual(["short link", "actions"]);
    expect(wrapper.text()).not.toContain("99");

    const copyButton = wrapper.get('button[aria-label="copy short link"]');
    expect(copyButton.attributes("title")).toBe("copy short link");
    await copyButton.trigger("click");
    expect(copyMock).toHaveBeenCalledWith(
      expect.stringMatching(/\/s\/Ab12Cd34$/),
      "Copied short link",
    );
  });

  it("persists guest preview links in localStorage without hitting backend", async () => {
    localStorage.setItem(
      GUEST_URL_SHORTENER_KEY,
      JSON.stringify([
        {
          id: -1,
          code: "Zz11Yy22",
          original_url: "https://example.org/stored",
          title: "Stored",
          clicks: 0,
          created_at: "2026-01-01T00:00:00.000Z",
        },
      ]),
    );

    const wrapper = mount(UrlShortenerPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("Zz11Yy22");
    expect(wrapper.text()).toContain("https://example.org/stored");
    expect(apiGet).not.toHaveBeenCalled();
  });
});
