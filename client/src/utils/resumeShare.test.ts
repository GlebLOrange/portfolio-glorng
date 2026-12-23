import { flushPromises, mount } from "@vue/test-utils";
import { createMemoryHistory, createRouter } from "vue-router";
import { ref } from "vue";
import { beforeEach, describe, expect, it, vi } from "vitest";

import ProfilePage from "@/pages/ProfilePage.vue";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import type { ResumeProfileSelection } from "@/types";
import {
  appliedShareSelection,
  buildShareProfilePath,
  formatShareCutNote,
  profileSeoTitle,
  skillId,
} from "@/utils/resumeShare";

const apiGet = vi.fn();

vi.mock("@/composables/useApi", () => ({
  api: {
    get: (...args: unknown[]) => apiGet(...args),
  },
}));

vi.mock("@/utils/pageSeo", () => ({
  applyPageSeo: vi.fn(),
}));

vi.mock("@/composables/useClipboard", () => ({
  useClipboard: () => ({
    copied: ref(false),
    copy: vi.fn(),
  }),
}));

vi.mock("@/components/resume/ExperienceList.vue", () => ({
  default: { name: "ExperienceList", props: ["experience"], template: "<div />" },
}));

vi.mock("@/components/resume/CaseStudies.vue", () => ({
  default: { name: "CaseStudies", props: ["projects"], template: "<div />" },
}));

describe("resumeShare", () => {
  it("derives skill ids", () => {
    expect(skillId("Python")).toBe("python");
    expect(skillId("Vue 3")).toBe("vue-3");
    expect(skillId("CI/CD (GitHub Actions)")).toBe("ci-cd");
  });

  it("builds deterministic share paths", () => {
    expect(
      buildShareProfilePath({
        projects: ["ssrf-safe-fetch", "cookie-auth-csrf"],
        skills: ["fastapi", "python"],
        sections: ["projects", "skills"],
      }),
    ).toBe(
      "/profile?sections=projects,skills&skills=fastapi,python&projects=cookie-auth-csrf,ssrf-safe-fetch",
    );
    expect(buildShareProfilePath({})).toBe("/profile");
  });

  it("formats the applied cut and SEO title like the server", () => {
    const applied = appliedShareSelection(
      { skills: ["python", "fastapi", "nope"], projects: ["cookie-auth-csrf"] },
      { ignored_skills: ["nope"] },
    );
    expect(formatShareCutNote(applied)).toBe(
      "skills: python, fastapi · projects: cookie-auth-csrf",
    );
    expect(
      profileSeoTitle({
        ...RESUME_FALLBACK,
        skills: [{ category: "Backend", items: ["Python", "FastAPI"] }],
        projects: [],
      }),
    ).toBe("Gleb.Y — Python, FastAPI");
  });
});

describe("ProfilePage", () => {
  beforeEach(() => {
    apiGet.mockReset();
  });

  it("renders a filtered profile from the API and notes ignored ids", async () => {
    const filtered: ResumeProfileSelection = {
      resume: {
        ...RESUME_FALLBACK,
        skills: [{ category: "Backend", items: ["Python", "FastAPI"] }],
        projects: [RESUME_FALLBACK.projects[0]!],
        experience: [],
        education: [],
        certifications: [],
        languages: [],
        links: { github: RESUME_FALLBACK.links.github },
      },
      ignored_skills: ["nope"],
      ignored_projects: [],
      ignored_sections: [],
    };
    apiGet.mockResolvedValue({ data: filtered });

    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: "/profile", name: "profile", component: ProfilePage }],
    });
    await router.push("/profile?skills=python,fastapi,nope&projects=cookie-auth-csrf");
    await router.isReady();

    const wrapper = mount(ProfilePage, {
      global: {
        plugins: [router],
        stubs: {
          ExperienceList: true,
          CaseStudies: {
            props: ["projects"],
            template: "<div class='cases'>{{ projects.map(p => p.name).join(', ') }}</div>",
          },
          FeedbackModal: true,
        },
      },
    });

    await flushPromises();
    await vi.waitFor(() => {
      expect(wrapper.text()).toContain("cookie auth & CSRF");
    });

    expect(apiGet).toHaveBeenCalled();
    expect(wrapper.text()).toContain("Gleb.Y");
    expect(wrapper.text()).toContain("Python");
    expect(wrapper.text()).toContain("FastAPI");
    expect(wrapper.text()).toContain("cookie auth & CSRF");
    expect(wrapper.text()).toContain("unknown skills: nope");
    expect(wrapper.text()).toContain("Shared cut");
    expect(wrapper.text()).toContain("skills: python, fastapi");
    expect(wrapper.text()).toContain("Copy link");
    expect(wrapper.text()).toContain("download full PDF");
  });

  it("falls back to the full profile when the query is empty", async () => {
    const full: ResumeProfileSelection = {
      resume: RESUME_FALLBACK,
      ignored_skills: [],
      ignored_projects: [],
      ignored_sections: [],
    };
    apiGet.mockResolvedValue({ data: full });

    const router = createRouter({
      history: createMemoryHistory(),
      routes: [{ path: "/profile", name: "profile", component: ProfilePage }],
    });
    await router.push("/profile");
    await router.isReady();

    const wrapper = mount(ProfilePage, {
      global: {
        plugins: [router],
        stubs: {
          ExperienceList: {
            props: ["experience"],
            template: "<div class='exp'>{{ experience.length }} roles</div>",
          },
          CaseStudies: true,
          FeedbackModal: true,
        },
      },
    });

    await flushPromises();
    await vi.waitFor(() => {
      expect(wrapper.text()).toContain(`${RESUME_FALLBACK.experience.length} roles`);
    });

    expect(wrapper.text()).toContain(`${RESUME_FALLBACK.experience.length} roles`);
    expect(wrapper.text()).toContain("Backend");
  });
});
