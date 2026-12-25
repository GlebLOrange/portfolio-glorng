import { mount } from "@vue/test-utils";
import { ref } from "vue";
import { afterEach, describe, expect, it, vi } from "vitest";
import { createMemoryHistory, createRouter } from "vue-router";

import ScrollControls from "@/components/layout/ScrollControls.vue";

const showArrowDown = ref(false);
const showToTop = ref(false);
vi.mock("@/composables/useScrollProgress", () => ({
  useScrollProgress: () => ({ showArrowDown, showToTop }),
}));
vi.mock("@/composables/useNextSectionScroll", () => ({
  useNextSectionScroll: () => ({ scrollToNextSection: vi.fn(), scrollToTop: vi.fn() }),
}));

const stubs = {
  IconActionButton: { template: '<button v-bind="$attrs"><slot /></button>' },
  ScrollArrowIcon: true,
};

afterEach(() => {
  showArrowDown.value = false;
  showToTop.value = false;
});

async function mountScrollControls(path = "/news"): Promise<ReturnType<typeof mount>> {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: "/", component: { template: "<div />" } },
      { path: "/news", component: { template: "<div />" } },
      { path: "/profile", component: { template: "<div />" } },
    ],
  });
  await router.push(path);
  await router.isReady();
  return mount(ScrollControls, { global: { stubs, plugins: [router] } });
}

describe("ScrollControls", () => {
  it("renders scroll-to-next on the fixed rail without Back", async () => {
    showArrowDown.value = true;
    const wrapper = await mountScrollControls();
    const btn = wrapper.get('[aria-label="Scroll to next section"]');
    expect(btn.classes()).toContain("scroll-rail-down");
    expect(btn.classes()).toContain("action-rail-outside-header");
    expect(wrapper.find('[aria-label="back"]').exists()).toBe(false);
  });

  it("keeps portfolio scroll-to-next on the outside rail", async () => {
    showArrowDown.value = true;
    const wrapper = await mountScrollControls("/");
    const down = wrapper.get('[aria-label="Scroll to next section"]');
    expect(down.classes()).toContain("action-rail-outside");
  });

  it("hides scroll-to-next when there is no next section", async () => {
    const wrapper = await mountScrollControls();
    expect(wrapper.find('[aria-label="Scroll to next section"]').exists()).toBe(false);
  });

  it("keeps to-the-top on the scroll-rail-up hook", async () => {
    showToTop.value = true;
    const wrapper = await mountScrollControls("/");
    const up = wrapper.get('[aria-label="To the top"]');
    expect(up.classes()).toContain("scroll-rail-up");
  });
});
