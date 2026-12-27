import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { computed, ref } from "vue";

import QrLibraryListItem from "@/components/admin/QrLibraryListItem.vue";
import { api } from "@/composables/useApi";
import QrGeneratorTool from "@/pages/tools/QrGeneratorTool.vue";
import type { QrListItem, QrStoredItem } from "@/types";

const mockCopy = vi.fn(async (_text: string) => true);
const fullPayload = `https://example.com/${"a".repeat(120)}`;
const previewPayload = `https://example.com/${"a".repeat(60)}…`;

const listItem: QrListItem = {
  id: 9,
  label: "long link",
  content_preview: previewPayload,
  error_level: "M",
  svg_url: "data:image/svg+xml;charset=utf-8,%3Csvg%2F%3E",
  created_at: "2026-12-20T00:00:00Z",
  updated_at: "2026-12-20T00:00:00Z",
};

const storedItem: QrStoredItem = {
  ...listItem,
  content: fullPayload,
  svg: "<svg></svg>",
};

const mockLoadOne = vi.fn(async (_id: number) => storedItem);

vi.mock("vue-router", () => ({
  useRoute: () => ({ path: "/tools/qr-generator", query: {}, meta: {} }),
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  RouterLink: { template: "<a><slot /></a>" },
}));

vi.mock("@/composables/useApi", () => ({
  api: {
    post: vi.fn(),
    patch: vi.fn(),
  },
}));

vi.mock("@/composables/useClipboard", () => ({
  useClipboard: () => ({ copy: mockCopy, copied: ref(false) }),
}));

vi.mock("@/composables/useQrLibrary", () => ({
  useQrLibrary: () => ({
    isLocalMode: computed(() => false),
    canReadLibrary: computed(() => true),
    canWriteLibrary: computed(() => true),
    loadOne: mockLoadOne,
    loadList: vi.fn(async () => {}),
    remove: vi.fn(async () => true),
    saveLocal: vi.fn(async () => storedItem),
    items: ref([listItem]),
    page: ref(1),
    total: ref(1),
    totalPages: ref(1),
    loading: ref(false),
    detailLoading: ref(false),
    deleting: ref(false),
    hasNextPage: computed(() => false),
    hasPreviousPage: computed(() => false),
    sort: ref("updated_desc"),
    goToPage: vi.fn(),
    toggleUpdatedSort: vi.fn(),
  }),
}));

describe("QrGeneratorTool copySaved", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    mockCopy.mockReset();
    mockLoadOne.mockReset();
    mockLoadOne.mockResolvedValue(storedItem);
    vi.mocked(api.post).mockReset();
    vi.mocked(api.post).mockResolvedValue({
      data: {
        content_preview: "http://localhost/",
        label: "this site",
        error_level: "M",
        svg: "<svg></svg>",
      },
    });
  });

  it("fetches the full stored payload instead of copying truncated content_preview", async () => {
    const wrapper = mount(QrGeneratorTool, {
      global: {
        stubs: {
          PageShell: { template: "<div><slot /><slot name='footer' /></div>" },
          RouterLink: true,
        },
      },
    });
    await flushPromises();

    const row = wrapper.findComponent(QrLibraryListItem);
    expect(row.exists()).toBe(true);
    row.vm.$emit("copy");
    await flushPromises();

    expect(mockLoadOne).toHaveBeenCalledWith(9);
    expect(mockCopy).toHaveBeenCalledWith(fullPayload);
    expect(mockCopy).not.toHaveBeenCalledWith(previewPayload);
  });

  it("copies SVG markup and flags stale preview after editing payload", async () => {
    const wrapper = mount(QrGeneratorTool, {
      global: {
        stubs: {
          PageShell: { template: "<div><slot /><slot name='footer' /></div>" },
          RouterLink: true,
        },
      },
    });
    await flushPromises();

    const copySvgBtn = wrapper.findAll("button").find((btn) => btn.text().trim() === "copy SVG");
    expect(copySvgBtn).toBeTruthy();
    await copySvgBtn!.trigger("click");
    expect(mockCopy).toHaveBeenCalledWith("<svg></svg>");

    const payloadInput = wrapper.findAllComponents({ name: "BaseInput" })[0];
    await payloadInput!.vm.$emit("update:modelValue", "https://changed.example/");
    await flushPromises();

    expect(wrapper.text()).toContain("payload changed");
  });
});
