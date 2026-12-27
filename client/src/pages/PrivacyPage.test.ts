/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PRIVACY_PAGE, PRIVACY_PAGE_RESUME } from "@/constants/privacyPage";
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

const resumeFlags = vi.hoisted(() => ({
  enabled: false,
}));

vi.mock("@/utils/publicSurface", () => ({
  get isResumeSurface() {
    return resumeFlags.enabled;
  },
  isResumeAllowedPath: (path: string) => path === "/" || path === "/privacy",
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
    resumeFlags.enabled = false;
  });

  it("shows summary cards, controls, infrastructure disclosures, and full-site defaults", async () => {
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

    expect(wrapper.get("h1").text()).toBe(PRIVACY_PAGE.title);
    expect(wrapper.text()).toContain(`updated ${PRIVACY_PAGE.updatedDate}`);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.sections.controls);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.sections.browser);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.sections.server);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.sections.other);

    for (const row of PRIVACY_PAGE.browserRows) {
      expect(wrapper.text()).toContain(row.name);
      expect(wrapper.text()).toContain(row.duration);
    }

    for (const row of PRIVACY_PAGE.serverRows) {
      expect(wrapper.text()).toContain(row.name);
    }
    expect(wrapper.text()).toContain("Redis");

    expect(wrapper.text()).toContain("Cloudflare");
    expect(wrapper.text()).toContain("Hetzner");
    expect(wrapper.text()).toContain("Sentry (server)");
    expect(wrapper.text()).toContain("Sentry (browser)");
    expect(wrapper.text()).toContain("Stripe");
    expect(wrapper.text()).toContain("PayPal");
    expect(wrapper.text()).toContain("Patreon");

    expect(wrapper.text()).toContain(PRIVACY_PAGE.monitoringRow.name);
    expect(wrapper.text()).toContain("essential: active");
    expect(wrapper.text()).toContain("monitoring: off");
    expect(wrapper.text()).not.toContain(PRIVACY_PAGE.analyticsService.label);

    expect(wrapper.text()).toContain(PRIVACY_PAGE.contact.heading);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.contact.body);
    expect(wrapper.findAll('[data-testid="contact-chip"]').length).toBeGreaterThan(0);

    await wrapper.get('button[type="button"]').trigger("click");
    expect(openCookiePreferences).toHaveBeenCalledTimes(1);
  });

  it("lists _ga / _ga_* for 2 years and omits _gid when analytics is enabled", () => {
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

    expect(wrapper.text()).toContain(`updated ${PRIVACY_PAGE.updatedDate}`);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.analyticsRow.name);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.analyticsRow.duration);
    expect(wrapper.text()).toContain(PRIVACY_PAGE.analyticsService.label);
    expect(wrapper.text()).not.toContain("_gid");
    expect(wrapper.text()).not.toContain("24 hours");
  });

  it("omits accounts, tools, and donations on the resume surface while keeping infrastructure", () => {
    resumeFlags.enabled = true;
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

    const text = wrapper.text().toLowerCase();
    expect(wrapper.get("h1").text()).toBe(PRIVACY_PAGE_RESUME.title);
    expect(wrapper.text()).toContain("cc_cookie");
    expect(wrapper.text()).toContain("theme");
    expect(wrapper.text()).toContain("rate limits");
    expect(wrapper.text()).toContain("Cloudflare");
    expect(wrapper.text()).toContain("Hetzner");
    expect(text).not.toContain("jwt");
    expect(text).not.toContain("access_token");
    expect(text).not.toContain("refresh_token");
    expect(text).not.toContain("feedback");
    expect(text).not.toContain("weather");
    expect(text).not.toContain("qr");
    expect(text).not.toContain("short link");
    expect(text).not.toContain("donation");
    expect(text).not.toContain("stripe");
  });
});
