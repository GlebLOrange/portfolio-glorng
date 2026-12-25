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

  it("shows signed-out portfolio, tools, and news links and no admin link", async () => {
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
    expect(links).toEqual(expect.arrayContaining(["portfolio", "tools", "news"]));
    expect(wrapper.get('a[href="/tools"]').text()).toContain("tools");
    expect(wrapper.get('a[href="/news"]').text()).toContain("news");
    expect(wrapper.find('a[href="/login"]').exists()).toBe(false);
    expect(wrapper.find('a[href="/admin"]').exists()).toBe(false);
    expect(wrapper.text()).not.toContain("admin");
  });

  it("parks the desktop theme toggle on the outside header rail", async () => {
    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: "/", component: { template: "<div />" } }],
    });
    await router.push("/");
    await router.isReady();

    const wrapper = mount(NavBar, {
      global: {
        plugins: [router],
        stubs: { NavMobileMenu: true },
      },
    });

    const themes = wrapper.findAll('button[aria-label^="Color theme"]');
    expect(themes.length).toBeGreaterThanOrEqual(1);
    const desktop = themes.find((btn) => btn.classes().includes("action-rail-header-out"));
    expect(desktop).toBeTruthy();
    expect(desktop?.classes()).toContain("hidden");
    expect(desktop?.classes()).toContain("md:inline-flex");
    expect(wrapper.find("header > .action-rail-header-out").exists()).toBe(false);
  });

  it("leaves portfolio section links out of the header", async () => {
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

    expect(wrapper.find('nav[aria-label="portfolio sections"]').exists()).toBe(false);
  });
});
