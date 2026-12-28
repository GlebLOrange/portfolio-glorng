import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import FileShareTool from "@/pages/admin/tools/FileShareTool.vue";
import { useAuthStore } from "@/stores/auth";
import { SUPERUSER_PERMISSION } from "@/utils/permissions";

const { getMock, toastMock } = vi.hoisted(() => ({
  getMock: vi.fn(),
  toastMock: vi.fn(),
}));

vi.mock("@/composables/useApi", () => ({
  api: { get: getMock, post: vi.fn(), delete: vi.fn() },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: toastMock }),
}));

vi.mock("@/composables/useClipboard", () => ({
  useClipboard: () => ({ copy: vi.fn() }),
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: { template: "<div><slot /></div>" },
}));

const pageSource = readFileSync(resolve(__dirname, "./FileShareTool.vue"), "utf8");
const panelSource = readFileSync(
  resolve(__dirname, "../../../components/tools/FileSharePanel.vue"),
  "utf8",
);

describe("FileShareTool", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    getMock.mockReset();
    toastMock.mockReset();
  });

  it("drops nested ItemCard and admin skeleton/footer wrappers", () => {
    expect(pageSource).not.toMatch(/ItemCard/);
    expect(panelSource).not.toMatch(/AdminListSkeleton/);
    expect(panelSource).not.toMatch(/AdminListFooter/);
  });

  it("toasts when file list load fails", async () => {
    getMock.mockRejectedValue(new Error("network down"));

    mount(FileShareTool);
    await vi.waitFor(() => expect(getMock).toHaveBeenCalled());

    expect(toastMock).toHaveBeenCalledWith("network down", "error");
  });

  it("shows upload limits and TTL for writers and hides write actions for readers", async () => {
    const auth = useAuthStore();
    auth.user = {
      id: "1",
      email: "owner@example.com",
      permissions: [SUPERUSER_PERMISSION],
      is_verified: true,
      display_name: "Owner",
      timezone: "UTC",
      preferences: {},
      created_at: "2026-01-01T00:00:00Z",
    };
    getMock.mockResolvedValue({
      data: {
        items: [
          {
            id: 7,
            code: "abc123",
            original_filename: "notes.txt",
            file_size: 2048,
            content_type: "text/plain",
            downloads: 2,
            expires_at: "2027-01-01T00:00:00Z",
            created_at: "2026-12-28T00:00:00Z",
          },
        ],
        total: 1,
        pages: 1,
        page: 1,
        per_page: 20,
      },
    });

    const writerWrapper = mount(FileShareTool);
    await flushPromises();

    expect(writerWrapper.text()).toContain("Max 100 MB");
    expect(writerWrapper.text()).toContain("24h");
    expect(writerWrapper.find('[aria-label="download notes.txt"]').exists()).toBe(true);
    expect(writerWrapper.find('[aria-label="delete notes.txt"]').exists()).toBe(true);

    auth.user = {
      ...auth.user,
      id: "2",
      permissions: ["file-share:read"],
    };
    const readerWrapper = mount(FileShareTool);
    await flushPromises();

    expect(readerWrapper.text()).toContain("view only");
    expect(readerWrapper.text()).not.toContain("upload & share");
    expect(readerWrapper.find('[aria-label="delete notes.txt"]').exists()).toBe(false);
    expect(readerWrapper.find('[aria-label="download notes.txt"]').exists()).toBe(true);
  });
});
