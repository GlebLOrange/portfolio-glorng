/**
 * @vitest-environment jsdom
 */
import { flushPromises, mount } from "@vue/test-utils";
import { afterEach, describe, expect, it, vi } from "vitest";

import DbMaintenanceTool from "@/pages/admin/tools/DbMaintenanceTool.vue";

const { getMock, postMock } = vi.hoisted(() => ({
  getMock: vi.fn(),
  postMock: vi.fn(),
}));

vi.mock("@/composables/useApi", () => ({
  api: { get: getMock, post: postMock },
}));

vi.mock("@/components/layout/PageShell.vue", () => ({
  default: { template: "<div><slot /></div>" },
}));

vi.mock("@/components/ui/ConfirmDialog.vue", () => ({
  default: {
    name: "ConfirmDialog",
    props: {
      open: Boolean,
      title: String,
      confirmLabel: String,
      loadingLabel: String,
      loading: Boolean,
      danger: Boolean,
    },
    emits: ["confirm", "cancel"],
    template: `
      <div v-if="open" data-testid="confirm-dialog">
        <p>{{ title }}</p>
        <slot />
        <button type="button" data-testid="confirm-run" @click="$emit('confirm')">
          {{ confirmLabel }}
        </button>
        <button type="button" @click="$emit('cancel')">cancel</button>
      </div>
    `,
  },
}));

vi.mock("@/components/admin/TurnstileWidget.vue", () => ({
  default: {
    name: "TurnstileWidget",
    props: { siteKey: { type: String, required: true } },
    emits: ["update:token", "error"],
    methods: {
      reset() {
        this.$emit("update:token", "");
      },
    },
    template:
      '<button type="button" data-testid="fake-captcha" @click="$emit(\'update:token\', \'tok\')">captcha</button>',
  },
}));

afterEach(() => {
  getMock.mockReset();
  postMock.mockReset();
});

const readyStatus = {
  site_key: "site",
  enabled: true,
  host_jobs_ready: true,
  status: "idle",
  detail: "",
  job: "",
  report: "",
  last_outcomes: {},
};

function syncRunButton(wrapper: ReturnType<typeof mount>) {
  const row = wrapper.findAll("li").find((li) => li.text().includes("calendar sync"));
  expect(row).toBeDefined();
  return row!.find("button");
}

describe("DbMaintenanceTool", () => {
  it("keeps job buttons disabled until a captcha token exists", async () => {
    getMock.mockResolvedValue({ data: readyStatus });

    const wrapper = mount(DbMaintenanceTool);
    await flushPromises();

    const sync = syncRunButton(wrapper);
    expect(sync.attributes("disabled")).toBeDefined();

    await wrapper.get('[data-testid="fake-captcha"]').trigger("click");
    await flushPromises();

    expect(sync.attributes("disabled")).toBeUndefined();
  });

  it("posts chosen job with turnstile token", async () => {
    getMock.mockResolvedValue({ data: readyStatus });
    postMock.mockResolvedValue({
      data: { status: "running", detail: "sync is running", job: "sync", report: "" },
    });

    const wrapper = mount(DbMaintenanceTool);
    await flushPromises();

    await wrapper.get('[data-testid="fake-captcha"]').trigger("click");
    await flushPromises();

    await syncRunButton(wrapper).trigger("click");
    await flushPromises();

    expect(wrapper.get('[data-testid="confirm-dialog"]').text()).toContain(
      "run calendar sync",
    );
    expect(postMock).not.toHaveBeenCalled();

    await wrapper.get('[data-testid="confirm-run"]').trigger("click");
    await flushPromises();

    expect(postMock).toHaveBeenCalledWith("/admin/maintenance/run", {
      turnstile_token: "tok",
      job: "sync",
    });
  });
});
