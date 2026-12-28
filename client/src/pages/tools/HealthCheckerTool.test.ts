import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import HealthCheckerTool from "@/pages/tools/HealthCheckerTool.vue";
import { useAuthStore } from "@/stores/auth";
import { SUPERUSER_PERMISSION } from "@/utils/permissions";

const { getMock, deleteMock } = vi.hoisted(() => ({
  getMock: vi.fn(),
  deleteMock: vi.fn(),
}));

vi.mock("@/composables/useApi", () => ({
  api: {
    get: getMock,
    post: vi.fn(),
    patch: vi.fn(),
    delete: deleteMock,
  },
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: { template: "<div><slot /></div>" },
}));

const pageSource = readFileSync(resolve(__dirname, "./HealthCheckerTool.vue"), "utf8");
const panelSource = readFileSync(
  resolve(__dirname, "../../components/tools/HealthCheckerPanel.vue"),
  "utf8",
);

const sampleMonitor = {
  id: 11,
  url: "https://example.com",
  label: "Example",
  interval_minutes: 5,
  enabled: true,
  last_status_code: 200,
  last_response_ms: 84,
  last_ok: true,
  last_error: null,
  last_checked_at: "2026-12-28T00:00:00Z",
  uptime_percent: 99.9,
  ssl_expires_at: "2027-06-01T00:00:00Z",
  dns: [{ family: "A", address: "93.184.216.34" }],
  created_at: "2026-12-20T00:00:00Z",
};

describe("HealthCheckerTool", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    getMock.mockReset();
    deleteMock.mockReset();
    getMock.mockImplementation((url: string) => {
      if (url === "/tools/health-checker") {
        return Promise.resolve({
          data: { items: [sampleMonitor], total: 1, pages: 1, page: 1, per_page: 20 },
        });
      }
      return Promise.resolve({ data: { items: [] } });
    });
  });

  it("drops nested ItemCard and admin skeleton/footer wrappers", () => {
    expect(pageSource).not.toMatch(/ItemCard/);
    expect(panelSource).not.toMatch(/AdminListSkeleton/);
    expect(panelSource).not.toMatch(/AdminListFooter/);
  });

  it("renders monitor details and opens confirmation dialog before deleting", async () => {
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

    const wrapper = mount(HealthCheckerTool, {
      global: { stubs: { teleport: true } },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("Example");
    expect(wrapper.text()).toContain("99.9%");
    expect(wrapper.text()).toContain("93.184.216.34");

    const delBtn = wrapper.find('[aria-label="delete Example"]');
    expect(delBtn.exists()).toBe(true);
    await delBtn.trigger("click");

    expect(deleteMock).not.toHaveBeenCalled();
    expect(wrapper.text()).toContain("delete health monitor");
  });

  it("shows view-only banner and hides write controls for read-only users", async () => {
    const auth = useAuthStore();
    auth.user = {
      id: "2",
      email: "reader@example.com",
      permissions: ["health-checker:read"],
      is_verified: true,
      display_name: "Reader",
      timezone: "UTC",
      preferences: {},
      created_at: "2026-01-01T00:00:00Z",
    };

    const wrapper = mount(HealthCheckerTool, {
      global: { stubs: { teleport: true } },
    });
    await flushPromises();

    expect(wrapper.text()).toContain("view only");
    expect(wrapper.find('[aria-label="delete Example"]').exists()).toBe(false);
    expect(wrapper.text()).not.toContain("check now");
  });
});
