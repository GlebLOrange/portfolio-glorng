/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

import {
  NOT_FOUND_DEFAULT,
  NOT_FOUND_PATH_CONTEXTS,
  NOT_FOUND_RECOVERY,
} from "@/constants/notFoundPage";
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
  get isConstrainedSurface() {
    return mocks.isResumeSurface;
  },
}));

const routerLinkStub = {
  props: ["to"],
  template: "<a :href=\"typeof to === 'string' ? to : '#'\"><slot /></a>",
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

    expect(wrapper.get("h1").text()).toBe(NOT_FOUND_DEFAULT.heading);
    expect(wrapper.text()).toContain("404");
    expect(wrapper.text()).toContain(NOT_FOUND_DEFAULT.body);
    expect(wrapper.text()).toContain("/this-does-not-exist");
    expect(wrapper.get("p.break-all").classes()).toContain("break-all");

    const hrefs = wrapper.findAll("a").map((link) => link.attributes("href"));
    expect(hrefs).toContain("/");
    expect(hrefs).toContain("/#experience");
    expect(hrefs).toContain("/tools");
    expect(hrefs).toContain("/news");
    expect(wrapper.text()).toContain(NOT_FOUND_RECOVERY.experience);
    expect(wrapper.text()).toContain(NOT_FOUND_RECOVERY.tools);
    expect(wrapper.text()).toContain(NOT_FOUND_RECOVERY.news);
    expect(wrapper.get("button").text()).toBe(NOT_FOUND_RECOVERY.goBack);
    expect(wrapper.text()).not.toMatch(/\bExperience\b/);
    expect(wrapper.text()).not.toMatch(/\bTools\b/);
    expect(wrapper.text()).not.toMatch(/\bNews\b/);
  });

  it("calls router.back when Go back is clicked", async () => {
    mocks.fullPath = "/missing";
    mocks.path = "/missing";
    mocks.isResumeSurface = false;
    mocks.back.mockClear();
    const historyLength = vi.spyOn(window.history, "length", "get").mockReturnValue(2);
    const wrapper = mountPage();

    await wrapper.get("button").trigger("click");
    expect(mocks.back).toHaveBeenCalledTimes(1);
    historyLength.mockRestore();
  });

  it("offers privacy recovery for mistyped privacy subpaths", () => {
    mocks.fullPath = "/privacy/asd";
    mocks.path = "/privacy/asd";
    mocks.isResumeSurface = false;
    const wrapper = mountPage();

    const hrefs = wrapper.findAll("a").map((link) => link.attributes("href"));
    expect(hrefs).toContain("/privacy");
    expect(wrapper.text()).toContain(NOT_FOUND_RECOVERY.privacy);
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
    ["/pricing", NOT_FOUND_PATH_CONTEXTS.pricing],
    ["/rates", NOT_FOUND_PATH_CONTEXTS.rates],
    ["/terms", NOT_FOUND_PATH_CONTEXTS.terms],
    ["/tos", NOT_FOUND_PATH_CONTEXTS.tos],
    ["/signup", NOT_FOUND_PATH_CONTEXTS.signup],
    ["/register", NOT_FOUND_PATH_CONTEXTS.register],
  ] as const)("shows warm copy for %s", (path, context) => {
    mocks.fullPath = path;
    mocks.path = path;
    mocks.isResumeSurface = false;
    const wrapper = mountPage();

    expect(wrapper.get("h1").text()).toBe(context.title);
    expect(wrapper.text()).toContain(context.body);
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
