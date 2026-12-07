/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { describe, expect, it, vi } from "vitest";

import PrivacyPage from "@/pages/PrivacyPage.vue";

const showPreferences = vi.fn();

vi.mock("vanilla-cookieconsent", () => ({
  showPreferences: (...args: unknown[]) => showPreferences(...args),
}));

vi.mock("@/constants/firebase", () => ({
  isFirebaseAnalyticsEnabled: false,
}));

vi.mock("@/constants/sentry", () => ({
  isSentryEnabled: false,
}));

const pageShellStub = {
  props: ["title", "breadcrumbs", "backTo", "omitHeading", "paddingY", "bodyWidth"],
  template: '<div data-testid="shell"><slot /></div>',
};

describe("PrivacyPage", () => {
  it("shows policy sections and opens cookie preferences", async () => {
    showPreferences.mockClear();
    const wrapper = mount(PrivacyPage, {
      global: {
        stubs: {
          PageShell: pageShellStub,
          ContactLinkChip: true,
          ToolbarPillButton: {
            template: '<button type="button" @click="$emit(\'click\')"><slot /></button>',
            emits: ["click"],
          },
        },
      },
    });

    expect(wrapper.get("h1").text()).toBe("privacy policy");
    expect(wrapper.text()).toContain("Last updated: 08.12.2026");
    expect(wrapper.text()).toContain("what data is collected");
    expect(wrapper.text()).toContain("cookies used");
    expect(wrapper.text()).toContain("access_token");
    expect(wrapper.text()).toContain("refresh_token");
    expect(wrapper.text()).toContain("Necessary");
    expect(wrapper.text()).toContain("cc_cookie");
    expect(wrapper.text()).toContain("Spotify API");
    expect(wrapper.text()).toContain("wttr.in");
    expect(wrapper.text()).toContain(
      "Optional analytics and error monitoring are currently disabled.",
    );
    expect(wrapper.text()).not.toContain("Firebase Analytics");

    await wrapper.get('button[type="button"]').trigger("click");
    expect(showPreferences).toHaveBeenCalledTimes(1);
  });
});
