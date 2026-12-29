import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { computed, ref } from "vue";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import ToolsPage from "@/pages/ToolsPage.vue";
import { publicToolsAsServices } from "@/platform/services";
import { groupServicesForToolsPage } from "@/utils/toolsPageGroups";

const replaceMock = vi.fn();
const useRouteMock = vi.fn(() => ({ query: {} as Record<string, string> }));
const canAccessMock = vi.fn((_slug: string) => false);
const isSuperuserRef = ref(false);

vi.mock("vue-router", () => ({
  useRoute: () => useRouteMock(),
  useRouter: () => ({ replace: replaceMock }),
  RouterLink: {
    name: "RouterLink",
    props: ["to"],
    template: "<a :href=\"typeof to === 'string' ? to : '#'\"><slot /></a>",
  },
}));

vi.mock("@/composables/usePermissions", () => ({
  usePermissions: () => ({
    can: () => false,
    canAccess: (slug: string) => canAccessMock(slug),
    isSuperuser: computed(() => isSuperuserRef.value),
  }),
}));

function stubDesktopViewport(): void {
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({
      matches: false,
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })),
  );
}

function stubMobileViewport(): void {
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({
      matches: query.includes("max-width"),
      media: query,
      addEventListener: vi.fn(),
      removeEventListener: vi.fn(),
    })),
  );
}

describe("ToolsPage catalog", () => {
  beforeEach(() => {
    sessionStorage.clear();
    replaceMock.mockClear();
    setActivePinia(createPinia());
    useRouteMock.mockReturnValue({ query: {} });
    canAccessMock.mockReturnValue(false);
    isSuperuserRef.value = false;
    stubDesktopViewport();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function mountPage(options: { attachTo?: HTMLElement } = {}) {
    return mount(ToolsPage, {
      ...options,
      global: {
        stubs: {
          PageShell: {
            props: ["title", "breadcrumbs", "backTo", "narrow", "bodyWidth"],
            template:
              '<div><h1>{{ title }}</h1><div data-testid="crumbs"><span v-for="(c, i) in breadcrumbs" :key="i">{{ c.label }}</span></div><slot /></div>',
          },
        },
      },
    });
  }

  function tileTitleCount(wrapper: ReturnType<typeof mountPage>, name: string): number {
    return wrapper.findAll("h3, h4").filter((heading) => heading.text().trim() === name).length;
  }

  it("shows unified bento sections for utilities and content for guests", async () => {
    const wrapper = mountPage();
    await flushPromises();

    const utils = wrapper.get("#utils");
    expect(utils.element.tagName.toLowerCase()).toBe("section");
    expect(utils.find("details").exists()).toBe(false);
    expect(wrapper.get("h1").text()).toMatch(/Tools\s*&\s*Services/i);
    expect(utils.get("#utils-heading").text()).toBe("utilities");
    const grid = utils.get('[data-presentation="public"]');
    expect(grid.classes()).toContain("page-launcher-grid");
    expect(utils.text()).toContain("weather");
    expect(utils.text()).toContain("calculator");
    expect(utils.text()).toContain("password generator");
    expect(utils.text()).toContain("qr generator");
    expect(utils.text()).toContain("url shortener");
    expect(utils.text()).toContain("quick math");
    expect(utils.findAll("a.page-tile")).toHaveLength(5);
    expect(tileTitleCount(wrapper, "url shortener")).toBe(1);
    expect(utils.text()).not.toContain("send email");
    expect(wrapper.text()).not.toContain("health");

    expect(wrapper.findAll("details")).toHaveLength(0);
    const content = wrapper.get("#content");
    expect(content.element.tagName.toLowerCase()).toBe("section");
    expect(content.get("#content-heading").text()).toBe("content");
    expect(content.text()).toContain("reviews");
    expect(content.text()).not.toContain("recipes");
    expect(wrapper.text()).not.toContain("server");
    expect(wrapper.text()).not.toContain("expenses");
    expect(wrapper.get('[data-testid="crumbs"]').text()).toBe("tools");
  });

  it("shows access-denied notice when redirected with access=denied", async () => {
    useRouteMock.mockReturnValue({ query: { access: "denied" } });
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.text()).toContain("You do not have access to that admin tool");
  });

  it("dismissing a notice drops its query key", async () => {
    useRouteMock.mockReturnValue({ query: { access: "denied", tab: "x" } });
    const wrapper = mountPage();
    await flushPromises();
    await wrapper.get('[data-notice="access"] button').trigger("click");
    expect(replaceMock).toHaveBeenCalledWith({ query: { tab: "x" } });
  });

  it("hides server and admin tiles from capability-only users", async () => {
    canAccessMock.mockImplementation((slug: string) => slug === "feedback");
    isSuperuserRef.value = false;

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.find("#server").exists()).toBe(false);
    expect(wrapper.text()).not.toContain("audit logs");
  });

  it("shows server section for superusers without duplicate tiles", async () => {
    isSuperuserRef.value = true;
    canAccessMock.mockImplementation(() => true);

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.get("#server-heading").text()).toBe("server");
    expect(wrapper.text()).toContain("audit logs");
    expect(wrapper.get("#server").element.tagName.toLowerCase()).toBe("section");
    expect(wrapper.get("#server").find("details").exists()).toBe(false);
    expect(tileTitleCount(wrapper, "weather")).toBe(1);
    expect(tileTitleCount(wrapper, "url shortener")).toBe(1);
  });

  it("keeps catalog sections expanded on mobile", async () => {
    stubMobileViewport();
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.findAll("details")).toHaveLength(0);
    expect(wrapper.get("#utils").element.tagName.toLowerCase()).toBe("section");
    expect(wrapper.get("#content").element.tagName.toLowerCase()).toBe("section");
    expect(wrapper.get("#content-heading").text()).toBe("content");
  });

  it("scrolls to the section named by an inbound #hash", async () => {
    stubMobileViewport();
    useRouteMock.mockReturnValue({ query: {}, hash: "#content" });
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.get("#content").exists()).toBe(true);
    expect(wrapper.get("#content-heading").exists()).toBe(true);
  });
});

describe("tools page group order", () => {
  it("lists utilities in rollout priority order then content showcases", () => {
    const sections = groupServicesForToolsPage(publicToolsAsServices());
    expect(sections.map((s) => s.label)).toEqual(["utilities", "content"]);
    expect(sections[0]?.services.map((tool) => tool.slug)).toEqual([
      "calculator",
      "password-generator",
      "qr-generator",
      "weather",
      "url-shortener",
    ]);
    expect(sections[1]?.services.map((tool) => tool.slug)).toEqual(["reviews"]);
  });

  it("excludes moved operator tools from the guest public catalog", () => {
    const slugs = publicToolsAsServices().map((tool) => tool.slug);
    expect(slugs).not.toContain("health-checker");
    expect(slugs).not.toContain("expenses");
    expect(slugs).not.toContain("recipes");
    expect(slugs).toContain("weather");
  });
});
