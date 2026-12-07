/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

import NotFoundPage from "@/pages/NotFoundPage.vue";

const mocks = vi.hoisted(() => ({
  fullPath: "/this-does-not-exist",
  path: "/this-does-not-exist",
  isResumeSurface: false,
  back: vi.fn(),
  push: vi.fn(),
}));

vi.mock("vue-router", () => ({
  useRoute: () => ({ fullPath: mocks.fullPath, path: mocks.path }),
  useRouter: () => ({ back: mocks.back, push: mocks.push }),
}));

vi.mock("@/utils/publicSurface", () => ({
  get isResumeSurface() {
    return mocks.isResumeSurface;
  },
}));

const routerLinkStub = {
  props: ["to"],
  template: '<a :href="typeof to === \'string\' ? to : \'#\'"><slot /></a>',
};

function mountPage() {
  return mount(NotFoundPage, {
    global: {
      stubs: { RouterLink: routerLinkStub },
    },
  });
}

describe("NotFoundPage", () => {
  it("shows the heading, helper copy, path, Home, Go back, and recovery links", () => {
    mocks.fullPath = "/this-does-not-exist";
    mocks.path = "/this-does-not-exist";
    mocks.isResumeSurface = false;
    const wrapper = mountPage();

    expect(wrapper.get("h1").text()).toBe("This path isn't on Gleb.Y.");
    expect(wrapper.text()).toContain("404");
    expect(wrapper.text()).toContain("Check the URL or jump to a section below.");
    expect(wrapper.text()).toContain("/this-does-not-exist");
    expect(wrapper.get("p.break-all").classes()).toContain("break-all");

    const hrefs = wrapper.findAll("a").map((link) => link.attributes("href"));
    expect(hrefs).toContain("/");
    expect(hrefs).toContain("/#experience");
    expect(hrefs).toContain("/tools");
    expect(hrefs).toContain("/news");
    expect(wrapper.text()).toContain("experience");
    expect(wrapper.text()).toContain("tools");
    expect(wrapper.text()).toContain("news");
    expect(wrapper.get("button").text()).toBe("Go back");
    expect(wrapper.text()).not.toMatch(/\bExperience\b/);
    expect(wrapper.text()).not.toMatch(/\bTools\b/);
    expect(wrapper.text()).not.toMatch(/\bNews\b/);
  });

  it("calls router.back when Go back is clicked", async () => {
    mocks.fullPath = "/missing";
    mocks.path = "/missing";
    mocks.isResumeSurface = false;
    mocks.back.mockClear();
    const wrapper = mountPage();

    await wrapper.get("button").trigger("click");
    expect(mocks.back).toHaveBeenCalledTimes(1);
  });

  it("offers privacy recovery for mistyped privacy subpaths", () => {
    mocks.fullPath = "/privacy/asd";
    mocks.path = "/privacy/asd";
    mocks.isResumeSurface = false;
    const wrapper = mountPage();

    const hrefs = wrapper.findAll("a").map((link) => link.attributes("href"));
    expect(hrefs).toContain("/privacy");
    expect(wrapper.text()).toContain("privacy");
    expect(wrapper.text()).toContain("/privacy/asd");
  });

  it("limits recovery links on the resume surface", () => {
    mocks.fullPath = "/tools";
    mocks.path = "/tools";
    mocks.isResumeSurface = true;
    const wrapper = mountPage();

    const hrefs = wrapper.findAll("a").map((link) => link.attributes("href"));
    expect(hrefs).toContain("/");
    expect(hrefs).toContain("/privacy");
    expect(hrefs).not.toContain("/tools");
    expect(hrefs).not.toContain("/news");
    expect(hrefs).not.toContain("/#experience");
  });

  it.each([
    ["/pricing", "No public price list here.", "Compensation is role- and contract-specific"],
    ["/rates", "No public price list here.", "Compensation is role- and contract-specific"],
    ["/terms", "No public terms page.", "personal portfolio"],
    ["/tos", "No public terms page.", "personal portfolio"],
    ["/signup", "Signup isn't open.", "no public registration"],
    ["/register", "Signup isn't open.", "no public registration"],
  ] as const)("shows warm copy for %s", (path, title, bodySnippet) => {
    mocks.fullPath = path;
    mocks.path = path;
    mocks.isResumeSurface = false;
    const wrapper = mountPage();

    expect(wrapper.get("h1").text()).toBe(title);
    expect(wrapper.text()).toContain(bodySnippet);
    expect(wrapper.text()).toContain(path);
  });

  it("offers privacy recovery for terms paths", () => {
    mocks.fullPath = "/terms";
    mocks.path = "/terms";
    mocks.isResumeSurface = false;
    const wrapper = mountPage();

    const hrefs = wrapper.findAll("a").map((link) => link.attributes("href"));
    expect(hrefs).toContain("/privacy");
  });
});
