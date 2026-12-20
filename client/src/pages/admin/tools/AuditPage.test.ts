import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import { api } from "@/composables/useApi";
import AuditPage from "@/pages/admin/tools/AuditPage.vue";

vi.mock("@/composables/useApi", () => ({
  api: {
    get: vi.fn(),
  },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: vi.fn() }),
}));

vi.mock("vue-router", () => ({
  useRoute: () => ({ path: "/admin/audit", query: {}, meta: {} }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  RouterLink: { template: "<a><slot /></a>" },
}));

describe("AuditPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.mocked(api.get).mockReset();
    vi.mocked(api.get).mockResolvedValue({
      data: {
        items: [
          {
            id: 1,
            occurred_at: "2026-12-20T12:00:00Z",
            category: "security",
            action: "login",
            actor_type: "user",
            actor_id: 1,
            source: "api",
            resource_type: null,
            resource_id: null,
            metadata: null,
            request_id: "req-1",
          },
        ],
        total: 1,
      },
    });
  });

  it("renders ChevronIcon component in audit rows without unresolved-component warnings", async () => {
    const warnSpy = vi.spyOn(console, "warn").mockImplementation(() => {});
    const wrapper = mount(AuditPage, {
      global: {
        stubs: {
          PageShell: { template: "<div><slot /><slot name='footer' /></div>" },
          RouterLink: true,
        },
      },
    });
    await flushPromises();

    expect(wrapper.findComponent(ChevronIcon).exists()).toBe(true);
    expect(wrapper.find("chevronicon").exists()).toBe(false);
    const unresolved = warnSpy.mock.calls.some((args) =>
      String(args[0] ?? "").includes("Failed to resolve component: ChevronIcon"),
    );
    expect(unresolved).toBe(false);
    warnSpy.mockRestore();
  });
});
