/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import PrivacyPage from "@/pages/PrivacyPage.vue";

const openCookiePreferences = vi.fn();

vi.mock("@/composables/useCookieConsentState", async (importActual) => {
  const actual = await importActual<typeof import("@/composables/useCookieConsentState")>();
  return {
    ...actual,
    openCookiePreferences: (...args: unknown[]) => openCookiePreferences(...args),
  };
});

const firebaseFlags = vi.hoisted(() => ({
  analyticsEnabled: false,
}));

vi.mock("@/constants/firebase", () => ({
  get isFirebaseAnalyticsEnabled() {
    return firebaseFlags.analyticsEnabled;
  },
}));

vi.mock("@/constants/sentry", () => ({
  isSentryEnabled: true,
}));

const pageShellStub = {
  props: ["title", "breadcrumbs", "backTo", "omitHeading", "paddingY", "bodyWidth"],
  template: '<div data-testid="shell"><slot /></div>',
};

describe("PrivacyPage", () => {
  beforeEach(() => {
    firebaseFlags.analyticsEnabled = false;
  });

  it("shows the three-group register, monitoring label, and JWT site defaults", async () => {
    openCookiePreferences.mockClear();
    const wrapper = mount(PrivacyPage, {
      global: {
        stubs: {
          PageShell: pageShellStub,
          ContactLinkChip: {
            props: ["link"],
            template: '<a data-testid="contact-chip">{{ link.label }}</a>',
          },
          ToolbarPillButton: {
            template: '<button type="button" @click="$emit(\'click\')"><slot /></button>',
            emits: ["click"],
          },
        },
      },
    });

    expect(wrapper.get("h1").text()).toBe("privacy policy");
    expect(wrapper.text()).toContain("updated 20.12.2026");
    expect(wrapper.text()).toContain("this browser");
    expect(wrapper.text()).toContain("this server");
    expect(wrapper.text()).toContain("other services");

    expect(wrapper.text()).toContain("access_token");
    expect(wrapper.text()).toContain("refresh_token");
    expect(wrapper.text()).toContain("cc_cookie");
    expect(wrapper.text()).toContain("local notes");
    expect(wrapper.text()).toContain("default 30 minutes");
    expect(wrapper.text()).toContain("default 7 days");

    expect(wrapper.text()).toContain("account");
    expect(wrapper.text()).toContain("messages");
    expect(wrapper.text()).toContain("rate limits");
    expect(wrapper.text()).toContain("Redis");

    expect(wrapper.text()).toContain("Spotify");
    expect(wrapper.text()).toContain("wttr.in");
    expect(wrapper.text()).toContain("Stripe");
    expect(wrapper.text()).toContain("PayPal");
    expect(wrapper.text()).toContain("Patreon");

    expect(wrapper.text()).toContain("sentry-* / sentryReplaySession");
    expect(wrapper.text()).toContain("monitoring");
    expect(wrapper.text()).toContain("essential: active");
    expect(wrapper.text()).toContain("monitoring: off");
    expect(wrapper.text()).not.toMatch(/sentry-\*[\s\S]*Analytics/i);
    expect(wrapper.text()).not.toContain("Firebase Analytics");

    expect(wrapper.text()).toContain("ask for a change");
    expect(wrapper.text()).toContain(
      "Contact is how to ask for deletion or a change to feedback or account data.",
    );
    expect(wrapper.findAll('[data-testid="contact-chip"]').length).toBeGreaterThan(0);

    await wrapper.get('button[type="button"]').trigger("click");
    expect(openCookiePreferences).toHaveBeenCalledTimes(1);
  });

  it("lists _ga / _ga_* for 2 years and omits _gid", () => {
    firebaseFlags.analyticsEnabled = true;
    const wrapper = mount(PrivacyPage, {
      global: {
        stubs: {
          PageShell: pageShellStub,
          ContactLinkChip: {
            props: ["link"],
            template: '<a data-testid="contact-chip">{{ link.label }}</a>',
          },
          ToolbarPillButton: {
            template: '<button type="button"><slot /></button>',
          },
        },
      },
    });

    expect(wrapper.text()).toContain("updated 20.12.2026");
    expect(wrapper.text()).toContain("_ga / _ga_*");
    expect(wrapper.text()).toContain("2 years");
    expect(wrapper.text()).not.toContain("_gid");
    expect(wrapper.text()).not.toContain("24 hours");
  });
});
