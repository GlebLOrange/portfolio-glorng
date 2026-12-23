import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import CaseStudies from "@/components/resume/CaseStudies.vue";
import type { Project } from "@/types";

const projects: Project[] = [
  {
    slug: "cookie-auth-csrf",
    name: "cookie auth & CSRF",
    description: "Browser sessions need CSRF without breaking Bearer clients.",
    tech: ["FastAPI", "cookies"],
    url: "https://gleblorange.github.io/portfolio-glorng/reference/security.html",
    problem: "Cookie auth CSRF risk.",
    approach: "Origin checks on mutating /api.",
    result: "Bad Origin rejected in production.",
  },
  {
    slug: "ssrf-safe-fetch",
    name: "SSRF-safe outbound fetch",
    description: "Server-side HTTP must not reach private networks.",
    tech: ["Python", "httpx"],
    url: "https://github.com/GlebLOrange/portfolio-glorng/blob/main/server/app/core/url_safety.py",
    problem: "SNI fails after DNS pin.",
    approach: "Connect to IP with Host + sni_hostname.",
    result: "Fail-closed public fetch with unit coverage.",
  },
];

describe("CaseStudies", () => {
  it("renders scan-first tiles with architecture diagrams, outcome, case fields, stack, and labelled links", () => {
    const wrapper = mount(CaseStudies, {
      props: { projects },
      global: { stubs: { RouterLink: { template: "<a><slot /></a>" } } },
    });

    expect(wrapper.findAll("details")).toHaveLength(projects.length);
    const cards = wrapper.findAll("article");
    expect(cards).toHaveLength(projects.length);

    const first = cards[0]!;
    const firstDiagram = first.get('svg[data-arch-diagram="cookie-auth-csrf"]');
    expect(firstDiagram.get("title").text()).toBe("cookie auth & CSRF");
    expect(first.text()).toContain("cookie auth & CSRF");
    expect(first.text()).toContain(projects[0]!.description);
    expect(first.text()).toContain("Result");
    expect(first.text()).toContain(projects[0]!.result!);
    expect(first.get("summary").text()).toContain("problem & approach");
    expect(first.text()).toContain("problem");
    expect(first.text()).toContain(projects[0]!.problem!);
    expect(first.text()).toContain("FastAPI");
    expect(first.text()).toContain("security docs");
    expect(first.text()).not.toContain(projects[0]!.url);

    const second = cards[1]!;
    const secondDiagram = second.get('svg[data-arch-diagram="ssrf-safe-fetch"]');
    expect(secondDiagram.get("title").text()).toBe("SSRF-safe outbound fetch");
    expect(second.text()).toContain("repository");
    expect(second.get("a.text-link").classes()).toContain("text-xs");
    expect(second.text()).not.toContain(projects[1]!.url);
  });

  it("uses the fallback schematic for unknown project slugs", () => {
    const wrapper = mount(CaseStudies, {
      props: {
        projects: [
          {
            slug: "unknown-system",
            name: "Unknown",
            description: "A new case study.",
            tech: ["Vue"],
            url: "/tools",
          },
        ],
      },
      global: {
        stubs: {
          RouterLink: {
            props: ["to"],
            template: '<a :href="to"><slot /></a>',
          },
        },
      },
    });

    const diagram = wrapper.get('svg[data-arch-diagram="unknown-system"]');
    expect(diagram.get("title").text()).toBe("Unknown architecture schematic");
    expect(wrapper.text()).toContain("Open");
  });
});
