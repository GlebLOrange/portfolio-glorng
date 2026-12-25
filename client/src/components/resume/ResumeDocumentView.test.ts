/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import ResumeDocumentView from "@/components/resume/ResumeDocumentView.vue";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";

const mocks = vi.hoisted(() => ({
  isResumeSurface: false,
}));

vi.mock("@/utils/publicSurface", () => ({
  get isResumeSurface() {
    return mocks.isResumeSurface;
  },
}));

vi.mock("@/components/resume/ExperienceList.vue", () => ({
  default: { name: "ExperienceList", template: "<div />" },
}));

vi.mock("@/components/resume/CaseStudies.vue", () => ({
  default: { name: "CaseStudies", template: "<div />" },
}));

function mountDocument(inquiryOpen = false) {
  return mount(ResumeDocumentView, {
    props: {
      mode: "portfolio",
      resume: RESUME_FALLBACK,
      inquiryOpen,
    },
    global: {
      stubs: {
        ResumeHero: true,
        ResumeAnchorBar: true,
        SkillsGrid: true,
        CaseStudies: true,
        ExperienceList: true,
        EducationList: true,
        GitHubReposStrip: true,
        ResumeLivePlatformCard: true,
        FeedbackModal: {
          name: "FeedbackModal",
          props: ["open", "intent"],
          template: '<div data-testid="feedback-modal-stub" />',
        },
      },
    },
  });
}

describe("ResumeDocumentView", () => {
  beforeEach(() => {
    mocks.isResumeSurface = false;
  });

  it("renders the inquiry CTA and modal on the full surface", () => {
    const wrapper = mountDocument();

    expect(wrapper.text()).toContain("send inquiry");
    expect(wrapper.find('[data-testid="feedback-modal-stub"]').exists()).toBe(true);
    expect(wrapper.find('a[href^="mailto:"]').exists()).toBe(true);

    const contact = wrapper.get("#contact");
    const grid = contact.get(".md\\:grid-cols-12");
    expect(grid.get("h2").text()).toBe("Contact");
    expect(grid.get("p").text()).toBe("ready to discuss a backend role?");
    expect(grid.find(".md\\:col-span-4").exists()).toBe(true);
    expect(grid.find(".md\\:col-span-8").exists()).toBe(true);
  });

  it("centers section links under the header in the content block", () => {
    const wrapper = mountDocument();
    const nav = wrapper.get('nav[aria-label="portfolio sections"]');

    expect(nav.classes()).toEqual(expect.arrayContaining(["sticky", "justify-center"]));
    expect(nav.element.parentElement?.classList.contains("portfolio-bento-shell")).toBe(true);
    expect(nav.element.parentElement?.firstElementChild).toBe(nav.element);
    expect(nav.findAll("a").map((link) => link.text())).toEqual([
      "about",
      "stack",
      "projects",
      "experience",
      "contact",
    ]);
  });

  it("hides the inquiry CTA and modal on the resume-only surface while keeping direct contacts", () => {
    mocks.isResumeSurface = true;
    const wrapper = mountDocument(true);

    expect(wrapper.text()).not.toContain("send inquiry");
    expect(wrapper.find('[data-testid="feedback-modal-stub"]').exists()).toBe(false);
    expect(wrapper.find('a[href^="mailto:"]').exists()).toBe(true);
    expect(wrapper.find('a[href*="github.com"]').exists()).toBe(true);
    expect(wrapper.find('a[href*="linkedin.com"]').exists()).toBe(true);
    expect(wrapper.find('a[href*="t.me"]').exists()).toBe(true);
  });
});
