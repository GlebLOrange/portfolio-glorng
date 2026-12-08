/**
 * @vitest-environment jsdom
 */
import { mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import EmailTool from "@/pages/admin/tools/EmailTool.vue";
import { EMAIL_DRAFT_STORAGE_KEY, writeEmailDraft } from "@/utils/emailDraft";

const { postMock, getMock, toastMock } = vi.hoisted(() => ({
  postMock: vi.fn(),
  getMock: vi.fn(),
  toastMock: vi.fn(),
}));

vi.mock("@/composables/useApi", () => ({
  api: { post: postMock, get: getMock },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: toastMock }),
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: { template: "<div><slot /></div>" },
}));

beforeEach(() => {
  setActivePinia(createPinia());
  getMock.mockResolvedValue({
    data: {
      from_address: "noreply@glorng.dev",
      reply_to: "operator@glorng.dev",
    },
  });
});

afterEach(() => {
  sessionStorage.clear();
  postMock.mockReset();
  getMock.mockReset();
  toastMock.mockReset();
});

describe("EmailTool", () => {
  it("loads envelope and shows From / Reply-To", async () => {
    const wrapper = mount(EmailTool);
    await vi.waitFor(() => {
      expect(wrapper.text()).toContain("from noreply@glorng.dev");
    });
    expect(wrapper.text()).toContain("reply-to operator@glorng.dev");
    expect(getMock).toHaveBeenCalledWith("/tools/email/envelope");
  });

  it("sanitizes preview HTML before rendering and shows envelope", async () => {
    postMock.mockResolvedValue({
      data: {
        html: '<p>Safe</p><script>alert("x")</script>',
        from_address: "noreply@glorng.dev",
        reply_to: "operator@glorng.dev",
        to: "preview@example.com",
      },
    });

    const wrapper = mount(EmailTool);
    await wrapper.get("#email-subject").setValue("Subject");
    await wrapper.get("#email-body").setValue("Body text");

    const previewBtn = wrapper
      .findAll("button")
      .find((b) => b.text().replace(/\s+/g, " ").trim().endsWith("preview"));
    expect(previewBtn).toBeDefined();
    await previewBtn!.trigger("click");

    expect(postMock).toHaveBeenCalledWith(
      "/tools/email/preview",
      expect.objectContaining({ subject: "Subject", body: "Body text" }),
    );
    await vi.waitFor(() => expect(wrapper.html()).toContain("Safe"));
    expect(wrapper.html()).not.toContain("<script");
    expect(wrapper.text()).toContain("preview@example.com");
  });

  it("consumes a sessionStorage draft on mount and clears it", async () => {
    writeEmailDraft({
      to: "user@example.com",
      subject: "Re: theme",
      body: "\n\n--- Original ---\nhello",
    });

    const wrapper = mount(EmailTool);
    await vi.waitFor(() => {
      expect((wrapper.get("#email-to").element as HTMLInputElement).value).toBe("user@example.com");
    });
    expect((wrapper.get("#email-subject").element as HTMLInputElement).value).toBe("Re: theme");
    expect((wrapper.get("#email-body").element as HTMLTextAreaElement).value).toContain("hello");
    expect(sessionStorage.getItem(EMAIL_DRAFT_STORAGE_KEY)).toBeNull();
  });
});
