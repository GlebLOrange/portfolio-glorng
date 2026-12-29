/**
 * @vitest-environment jsdom
 */
import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import SettingsPage from "@/pages/SettingsPage.vue";
import { useAuthStore } from "@/stores/auth";

const mocks = vi.hoisted(() => ({
  push: vi.fn().mockResolvedValue(undefined),
  toast: vi.fn(),
}));

vi.mock("vue-router", () => ({
  useRouter: () => ({ push: mocks.push }),
  RouterLink: {
    props: ["to"],
    template: "<a :href=\"typeof to === 'string' ? to : '#'\"><slot /></a>",
  },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: mocks.toast }),
}));

vi.mock("@/composables/useUserPreferences", () => ({
  DISPLAY_CURRENCIES: ["USD", "EUR", "PLN"],
  useUserPreferences: () => ({
    displayCurrency: { value: "USD" },
    loadPreferences: vi.fn().mockResolvedValue(undefined),
    saveDisplayCurrency: vi.fn().mockResolvedValue(undefined),
  }),
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: { template: "<div><slot /><slot name='footer' /></div>" },
}));

describe("SettingsPage", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.clearAllMocks();
    const auth = useAuthStore();
    auth.user = {
      id: "u1",
      email: "admin@admin.admin",
      permissions: ["*"],
      is_verified: true,
      display_name: "Admin",
      timezone: "UTC",
      preferences: {},
      created_at: "2026-01-01T00:00:00Z",
    };
  });

  it("changes password and redirects to /login after session revocation", async () => {
    const auth = useAuthStore();
    const changePassword = vi.spyOn(auth, "changePassword").mockImplementation(async () => {
      auth.clearUser();
    });

    const wrapper = mount(SettingsPage, {
      global: { stubs: { RouterLink: true } },
    });
    await flushPromises();

    await wrapper.get('button[aria-label="change password"]').trigger("click");
    await wrapper.get('input[name="current-password"]').setValue("OldPass123!");
    await wrapper.get('input[name="new-password"]').setValue("NewStrong123!");
    await wrapper.get('input[name="confirm-new-password"]').setValue("NewStrong123!");

    const forms = wrapper.findAll("form");
    const passwordForm = forms.at(-1);
    expect(passwordForm).toBeDefined();
    await passwordForm!.trigger("submit.prevent");
    await flushPromises();

    expect(changePassword).toHaveBeenCalledWith("OldPass123!", "NewStrong123!", "NewStrong123!");
    expect(auth.isAuthenticated).toBe(false);
    expect(mocks.push).toHaveBeenCalledWith("/login");
  });

  it("signs out from settings and returns home", async () => {
    const auth = useAuthStore();
    const logout = vi.spyOn(auth, "logout").mockImplementation(() => {
      auth.clearUser();
    });

    const wrapper = mount(SettingsPage, {
      global: { stubs: { RouterLink: true } },
    });
    await flushPromises();

    const signOutBtn = wrapper
      .findAll("button")
      .find((btn) => btn.text().toLowerCase().includes("sign out"));
    expect(signOutBtn).toBeDefined();
    await signOutBtn!.trigger("click");
    await flushPromises();

    expect(logout).toHaveBeenCalledTimes(1);
    expect(mocks.toast).toHaveBeenCalledWith("Signed out", "info");
    expect(mocks.push).toHaveBeenCalledWith("/");
  });
});
