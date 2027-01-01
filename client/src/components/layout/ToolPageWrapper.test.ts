import { mount } from "@vue/test-utils";
import { describe, expect, it } from "vitest";

import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";

const stubs = {
  PageShell: {
    props: [
      "title",
      "breadcrumbs",
      "backTo",
      "description",
      "iconSlug",
      "bodyWidth",
      "visibleHeading",
    ],
    template: `
      <div
        data-testid="page-shell"
        :data-title="title"
        :data-back="typeof backTo === 'string' ? backTo : ''"
        :data-description="description ?? ''"
        :data-icon="iconSlug ?? ''"
        :data-body-width="bodyWidth"
        :data-visible-heading="visibleHeading ? 'true' : 'false'"
        :data-crumbs="breadcrumbs.map((b) => b.label).join('/')"
      >
        <div v-if="$slots['header-meta']" data-testid="meta-slot"><slot name="header-meta" /></div>
        <div v-if="$slots['header-actions']" data-testid="actions-slot"><slot name="header-actions" /></div>
        <slot />
        <div v-if="$slots.footer" data-testid="footer-slot"><slot name="footer" /></div>
      </div>
    `,
  },
};

describe("ToolPageWrapper", () => {
  it("renders a framed M3 container inside PageShell with visible heading by default", () => {
    const wrapper = mount(ToolPageWrapper, {
      props: {
        title: "calculator",
        slug: "calculator",
        description: "Quick arithmetic and expression evaluation.",
        width: "sm",
      },
      global: { stubs },
      slots: { default: '<div data-testid="tool-body">calc</div>' },
    });

    const shell = wrapper.get('[data-testid="page-shell"]');
    expect(shell.attributes("data-title")).toBe("calculator");
    expect(shell.attributes("data-crumbs")).toBe("tools/calculator");
    expect(shell.attributes("data-back")).toBe("/tools");
    expect(shell.attributes("data-icon")).toBe("calculator");
    expect(shell.attributes("data-visible-heading")).toBe("true");
    expect(shell.attributes("data-body-width")).toBe("column");

    const frame = wrapper.get('[data-testid="tool-wrapper-frame"]');
    expect(frame.classes()).toContain("max-w-md");
    expect(frame.classes()).toContain("rounded-2xl");
    expect(frame.classes()).toContain("bg-surface-container-low");
    expect(frame.get('[data-testid="tool-body"]').text()).toBe("calc");
  });

  it("renders unframed workspace when framed is false", () => {
    const wrapper = mount(ToolPageWrapper, {
      props: {
        title: "weather",
        framed: false,
      },
      global: { stubs },
      slots: { default: '<div data-testid="tool-body">weather</div>' },
    });

    expect(wrapper.find('[data-testid="tool-wrapper-frame"]').exists()).toBe(false);
    expect(wrapper.get('[data-testid="tool-wrapper-unframed"]').text()).toBe("weather");
  });

  it("supports admin hub defaults and secondary, meta, actions, and footer slots", () => {
    const wrapper = mount(ToolPageWrapper, {
      props: {
        title: "audit log",
        hub: "admin",
        width: "lg",
      },
      global: { stubs },
      slots: {
        meta: "<span>local only</span>",
        actions: "<button>refresh</button>",
        default: "<p>primary</p>",
        secondary: "<p>saved list</p>",
        footer: "<nav>pagination</nav>",
      },
    });

    const shell = wrapper.get('[data-testid="page-shell"]');
    expect(shell.attributes("data-crumbs")).toBe("admin/audit log");
    expect(shell.attributes("data-back")).toBe("/admin");
    expect(wrapper.get('[data-testid="tool-wrapper-frame"]').classes()).toContain("max-w-3xl");
    expect(wrapper.get('[data-testid="meta-slot"]').text()).toBe("local only");
    expect(wrapper.get('[data-testid="actions-slot"]').text()).toBe("refresh");
    expect(wrapper.get('[data-testid="tool-wrapper-secondary"]').text()).toBe("saved list");
    expect(wrapper.get('[data-testid="footer-slot"]').text()).toBe("pagination");
  });
});
