import { flushPromises, mount } from "@vue/test-utils";
import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";

import RecipesPanel from "@/components/tools/RecipesPanel.vue";
import { api } from "@/composables/useApi";

vi.mock("vue-router", () => ({
  useRoute: () => ({ query: {}, path: "/recipes" }),
  useRouter: () => ({ replace: vi.fn(), push: vi.fn() }),
}));

vi.mock("@/composables/useApi", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

describe("RecipesPanel", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    vi.mocked(api.get).mockReset();
    vi.mocked(api.get).mockImplementation(async (url: string) => {
      if (url === "/tools/recipes/tags") {
        return { data: ["quick", "soup"] };
      }
      return {
        data: {
          items: [
            {
              id: 1,
              title: "Tomato Soup",
              ingredients: ["Tomatoes"],
              steps: ["Simmer"],
              notes: null,
              tags: ["quick", "soup"],
              image_url: null,
              prep_time: 10,
              cook_time: 20,
              servings: 2,
              created_at: "2026-01-01T00:00:00Z",
              updated_at: "2026-01-01T00:00:00Z",
            },
          ],
          total: 1,
          page: 1,
          per_page: 20,
          pages: 1,
        },
      };
    });
  });

  it("hides actions column for public guests and renders tag filter chips", async () => {
    const wrapper = mount(RecipesPanel, {
      global: {
        stubs: {
          RecipeDetailDrawer: true,
          RecipeFormDrawer: true,
          RecipeCookMode: true,
          ConfirmDialog: true,
        },
      },
    });
    await flushPromises();

    const headers = wrapper.findAll("thead th").map((th) => th.text().trim().toLowerCase());
    expect(headers).toEqual(["title", "meta"]);
    expect(headers).not.toContain("actions");

    const tagButtons = wrapper.get('[aria-label="filter recipes by tag"]').findAll("button");
    expect(tagButtons.map((btn) => btn.text().trim())).toEqual(["all", "#quick", "#soup"]);

    const soupBtn = tagButtons.find((btn) => btn.text().trim() === "#soup");
    await soupBtn!.trigger("click");
    expect(soupBtn!.attributes("aria-pressed")).toBe("true");
  });
});
