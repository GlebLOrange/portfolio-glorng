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

vi.mock("@/utils/featureFlags", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/utils/featureFlags")>();
  return {
    ...actual,
    isAiChatEnabled: vi.fn(() => true),
    isExpensesEnabled: vi.fn(() => true),
  };
});

import { isAiChatEnabled, isExpensesEnabled } from "@/utils/featureFlags";

function stubDesktopViewport(): void {
  vi.stubGlobal(
    "matchMedia",
    vi.fn((query: string) => ({
      matches: false, // not max-width:767px → desktop defaults open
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
    vi.mocked(isAiChatEnabled).mockReturnValue(true);
    vi.mocked(isExpensesEnabled).mockReturnValue(true);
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

  it("shows hub cards and a static content section for guests", async () => {
    const wrapper = mountPage();
    await flushPromises();

    const utils = wrapper.get("#utils");
    expect(utils.element.tagName.toLowerCase()).toBe("section");
    expect(utils.find("details").exists()).toBe(false);
    expect(wrapper.get("h1").text()).toMatch(/Tools\s*&\s*Services/i);
    const pills = utils.get('[aria-label="Utility tools"]');
    expect(pills.get("li a").classes()).toContain("min-h-14");
    expect(pills.text()).toContain("weather");
    expect(pills.text()).toContain("calculator");
    expect(pills.text()).toContain("password generator");
    expect(pills.text()).toContain("qr generator");
    expect(pills.text()).toContain("url shortener");
    expect(pills.text()).not.toContain("unit converter");
    expect(pills.text()).not.toContain("Coming soon");
    expect(pills.text()).not.toContain("demo");
    // Guest hub: 5 live public tools.
    expect(pills.findAll("li")).toHaveLength(5);
    expect(tileTitleCount(wrapper, "url shortener")).toBe(0);
    expect(utils.text()).not.toContain("Video Downloader");
    expect(utils.text()).not.toContain("send email");
    expect(wrapper.text()).not.toContain("health");

    expect(wrapper.findAll("details")).toHaveLength(0);
    const content = wrapper.get("#content");
    expect(content.element.tagName.toLowerCase()).toBe("section");
    expect(content.get("#content-heading").text()).toBe("content");
    expect(content.text()).toContain("recipes");
    expect(tileTitleCount(wrapper, "recipes")).toBe(1);
    expect(content.text()).toContain("demo");
    expect(content.text()).not.toContain("url shortener");
    expect(wrapper.text()).not.toContain("server");
    expect(wrapper.text()).not.toContain("expenses");
    expect(wrapper.text()).not.toContain("Everyday");
    expect(wrapper.get('[data-testid="crumbs"]').text()).toBe("tools");
  });

  it("shows video in the hub when authenticated with access", async () => {
    canAccessMock.mockImplementation((slug: string) => slug === "vid-download");

    const wrapper = mountPage();
    await flushPromises();

    const pills = wrapper.get("#utils").get('[aria-label="Utility tools"]');
    expect(pills.text()).toMatch(/video/i);
    expect(wrapper.find("#content").exists()).toBe(true);
    expect(wrapper.get("#content").text()).not.toMatch(/video/i);
    expect(tileTitleCount(wrapper, "video downloader")).toBe(0);
  });

  it("shows file share and data extract in the hub and yours on content cards", async () => {
    canAccessMock.mockImplementation((slug: string) =>
      ["expenses", "file-share", "data-extract"].includes(slug),
    );
    const wrapper = mountPage();
    await flushPromises();

    const pills = wrapper.get("#utils").get('[aria-label="Utility tools"]');
    expect(pills.text()).toMatch(/file share/i);
    expect(pills.text()).toMatch(/data extract/i);
    expect(wrapper.get("#content").text()).toContain("yours");
    expect(wrapper.get("#content").text()).toContain("track spending");
    expect(wrapper.get("#utils").text()).not.toContain("yours");
    expect(wrapper.find("#server").exists()).toBe(false);
  });

  it("shows expenses-off notice when redirected with expenses=off", async () => {
    useRouteMock.mockReturnValue({ query: { expenses: "off" } });
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.text()).toContain("Expenses are turned off on this deploy.");
  });

  it("shows access-denied notice when redirected with access=denied", async () => {
    useRouteMock.mockReturnValue({ query: { access: "denied" } });
    const wrapper = mountPage();
    await flushPromises();
    expect(wrapper.text()).toContain("You do not have access to that admin tool");
  });

  it("dismissing a notice drops its query key", async () => {
    useRouteMock.mockReturnValue({ query: { expenses: "off", tab: "x" } });
    const wrapper = mountPage();
    await flushPromises();
    await wrapper.get('[data-notice="expenses"] button').trigger("click");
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

  it("shows server section for superusers; hub stays without tile dupes", async () => {
    isSuperuserRef.value = true;
    canAccessMock.mockImplementation(() => true);

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.get("#server-heading").text()).toBe("server");
    expect(wrapper.text()).toContain("audit logs");
    const pills = wrapper.get("#utils").get('[aria-label="Utility tools"]');
    expect(pills.text()).toMatch(/AI Chat/i);
    expect(pills.text()).toMatch(/email|send/i);
    expect(wrapper.get("#server").element.tagName.toLowerCase()).toBe("section");
    expect(wrapper.get("#server").find("details").exists()).toBe(false);
    expect(wrapper.get("#server").text()).toContain("health");
    expect(wrapper.get("#utils").text()).toContain("weather");
    expect(tileTitleCount(wrapper, "weather")).toBe(0);
    expect(tileTitleCount(wrapper, "url shortener")).toBe(0);
    expect(tileTitleCount(wrapper, "ai chat")).toBe(0);
    expect(tileTitleCount(wrapper, "email")).toBe(0);
    expect(wrapper.get("#utils").text()).toContain("url shortener");
    expect(tileTitleCount(wrapper, "recipes")).toBe(1);
    expect(tileTitleCount(wrapper, "expenses")).toBe(1);
  });

  it("keeps expenses once when the catalog already lists them", async () => {
    canAccessMock.mockImplementation((slug: string) => slug === "expenses");
    isSuperuserRef.value = true;

    const wrapper = mountPage();
    await flushPromises();

    expect(tileTitleCount(wrapper, "expenses")).toBe(1);
    expect(wrapper.text()).toContain("audit logs");
  });

  it("omits ai chat when the feature flag is off", async () => {
    vi.mocked(isAiChatEnabled).mockReturnValue(false);
    isSuperuserRef.value = true;

    const wrapper = mountPage();
    await flushPromises();

    expect(wrapper.text()).toContain("audit logs");
    expect(wrapper.text()).not.toContain("ai chat");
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
  it("lists utils tab peers and url-shortener then content recipes", () => {
    const sections = groupServicesForToolsPage(publicToolsAsServices());
    expect(sections.map((s) => s.label)).toEqual(["utils", "content"]);
    expect(sections[0]?.services.map((tool) => tool.slug)).toEqual([
      "weather",
      "calculator",
      "password-generator",
      "qr-generator",
      "url-shortener",
    ]);
    expect(sections[1]?.services.map((tool) => tool.slug)).toEqual(["recipes"]);
  });

  it("excludes health-checker and vid-download from the guest public catalog", () => {
    const slugs = publicToolsAsServices().map((tool) => tool.slug);
    expect(slugs).not.toContain("health-checker");
    expect(slugs).not.toContain("vid-download");
    expect(slugs).not.toContain("expenses");
    expect(slugs).toContain("weather");
  });
});
