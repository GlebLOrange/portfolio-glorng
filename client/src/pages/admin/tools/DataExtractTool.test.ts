import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import DataExtractPanel from "@/components/tools/DataExtractPanel.vue";
import { useAuthStore } from "@/stores/auth";
import { SUPERUSER_PERMISSION } from "@/utils/permissions";

const mockGet = vi.fn();
const mockPost = vi.fn();

vi.mock("@/composables/useApi", () => ({
  api: {
    get: (...args: unknown[]) => mockGet(...args),
    post: (...args: unknown[]) => mockPost(...args),
  },
}));

const panelSource = readFileSync(
  resolve(__dirname, "../../../components/tools/DataExtractPanel.vue"),
  "utf8",
);

describe("DataExtractPanel", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    mockGet.mockReset();
    mockPost.mockReset();
    mockGet.mockResolvedValue({
      data: { items: [], total: 0, pages: 0, page: 1, per_page: 20 },
    });
  });

  it("drops redundant ToolLayout and cramped !w-max card chrome", () => {
    expect(panelSource).not.toMatch(/ToolLayout/);
    expect(panelSource).not.toMatch(/!w-max/);
    expect(panelSource).not.toMatch(/!bg-transparent/);
  });

  it("loads sample CSV, extracts rows into an accessible table, and clears cleanly", async () => {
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
    mockPost.mockResolvedValueOnce({
      data: {
        format: "csv",
        records: [
          { name: "coffee", amount: "3.50" },
          { name: "lunch", amount: "12.00" },
        ],
        meta: { row_count: 2, columns: ["name", "amount"], filename: "sample.csv" },
      },
    });

    const wrapper = mount(DataExtractPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("max 10 MB");

    const sampleBtn = wrapper
      .findAll("button")
      .find((b) => b.text().toLowerCase().includes("load sample csv"));
    expect(sampleBtn).toBeTruthy();
    await sampleBtn!.trigger("click");

    const extractBtn = wrapper
      .findAll("button")
      .find((b) => b.text().trim().toLowerCase() === "extract");
    expect(extractBtn).toBeTruthy();
    await extractBtn!.trigger("click");
    await flushPromises();

    expect(wrapper.find("table caption").text()).toContain("Extracted rows preview");
    expect(wrapper.findAll('th[scope="col"]').map((th) => th.text())).toEqual(["name", "amount"]);
    expect(wrapper.text()).toContain("coffee");
    expect(wrapper.text()).toContain("12.00");

    const clearBtn = wrapper
      .findAll("button")
      .find((b) => b.text().trim().toLowerCase() === "clear");
    expect(clearBtn).toBeTruthy();
    await clearBtn!.trigger("click");

    expect(wrapper.text()).toContain("no results yet");
  });

  it("hides import button and shows read-only status without write permission", async () => {
    const auth = useAuthStore();
    auth.user = {
      id: "2",
      email: "reader@example.com",
      permissions: ["data-extract:read"],
      is_verified: true,
      display_name: "Reader",
      timezone: "UTC",
      preferences: {},
      created_at: "2026-01-01T00:00:00Z",
    };

    const wrapper = mount(DataExtractPanel);
    await flushPromises();

    expect(wrapper.text()).toContain("view only");
    expect(wrapper.text()).not.toContain("import to db");
  });
});
