import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";
import { ref } from "vue";

import NavBar from "@/components/layout/NavBar.vue";

vi.mock("@/composables/useColorTheme", () => ({
  colorThemeResolved: ref("dark"),
  useColorTheme: () => ({
    preference: ref("dark"),
    cyclePreference: vi.fn(),
  }),
}));

vi.mock("@/composables/useScrollDirection", () => ({
  useScrollDirection: () => ({
    isHidden: ref(false),
    show: vi.fn(),
  }),
}));

describe("NavBar", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    Object.defineProperty(window, "matchMedia", {
      writable: true,
      value: vi.fn().mockImplementation((query: string) => ({
        matches: false,
        media: query,
        addEventListener: vi.fn(),
        removeEventListener: vi.fn(),
        addListener: vi.fn(),
        removeListener: vi.fn(),
        dispatchEvent: vi.fn(),
      })),
    });
    vi.stubGlobal(
      "ResizeObserver",
      class {
        observe(): void {}
        unobserve(): void {}
        disconnect(): void {}
      },
    );
  });

  it("uses an inline SVG logo and a visible Gleb.Y wordmark on the home link", async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: "/", component: { template: "<div />" } }],
    });
    await router.push("/");
    await router.isReady();

    const wrapper = mount(NavBar, {
      global: {
        plugins: [router],
        stubs: {
          NavMobileMenu: true,
          IconActionButton: true,
        },
      },
    });

    const home = wrapper.get('a[aria-label="Gleb.Y home"]');
    expect(home.classes()).toContain("min-h-11");
    expect(home.find("img").exists()).toBe(false);
    expect(home.find("svg").exists()).toBe(true);
    expect(home.find("svg").attributes("aria-hidden")).toBe("true");
    expect(home.text()).toContain("Gleb.Y");
  });

  it("shows signed-out Portfolio, Tools, and News links and no admin link", async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [
        { path: "/", component: { template: "<div />" } },
        { path: "/login", component: { template: "<div />" } },
        { path: "/tools", component: { template: "<div />" } },
        { path: "/news", component: { template: "<div />" } },
        { path: "/admin", component: { template: "<div />" } },
      ],
    });
    await router.push("/");
    await router.isReady();

    const wrapper = mount(NavBar, {
      global: {
        plugins: [router],
        stubs: {
          NavMobileMenu: true,
          IconActionButton: true,
        },
      },
    });

    const links = wrapper.findAll("a").map((link) => link.text());
    expect(links).toEqual(expect.arrayContaining(["Portfolio", "Tools", "News", "Login"]));
    expect(wrapper.get('a[href="/tools"]').text()).toContain("Tools");
    expect(wrapper.get('a[href="/news"]').text()).toContain("News");
    expect(wrapper.get('a[href="/login"]').text()).toContain("Login");
    expect(wrapper.find('a[href="/admin"]').exists()).toBe(false);
    expect(wrapper.text()).not.toContain("Admin");
  });
});
