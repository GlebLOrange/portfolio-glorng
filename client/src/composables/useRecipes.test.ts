import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { reactive } from "vue";

import { api } from "@/composables/useApi";
import { useRecipes } from "@/composables/useRecipes";
import type { Recipe } from "@/types";

const mockRoute = reactive({ query: {} as Record<string, string> });
const mockReplace = vi.fn(async () => {});

vi.mock("vue-router", () => ({
  useRoute: () => mockRoute,
  useRouter: () => ({ replace: mockReplace }),
}));

vi.mock("@/composables/useApi", () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: vi.fn() }),
}));

vi.mock("@/composables/usePermissions", () => ({
  usePermissions: () => ({ can: () => true }),
}));

function makeRecipe(overrides: Partial<Recipe> = {}): Recipe {
  return {
    id: 7,
    title: "Soup",
    ingredients: ["water"],
    steps: ["boil"],
    notes: null,
    tags: ["quick"],
    image_url: null,
    prep_time: 5,
    cook_time: 10,
    servings: 2,
    created_at: "2026-12-01T00:00:00Z",
    updated_at: "2026-12-01T00:00:00Z",
    ...overrides,
  };
}

describe("useRecipes save/delete error handling", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    mockRoute.query = {};
    mockReplace.mockReset();
    vi.mocked(api.get).mockReset();
    vi.mocked(api.post).mockReset();
    vi.mocked(api.put).mockReset();
    vi.mocked(api.delete).mockReset();
    vi.mocked(api.get).mockResolvedValue({
      data: { items: [], total: 0, page: 1, per_page: 12, total_pages: 0 },
    });
  });

  it("keeps form open and preserves unsaved input when saveRecipe fails", async () => {
    vi.mocked(api.post).mockRejectedValue(new Error("boom"));
    const state = useRecipes();

    state.openCreate();
    state.form.value.title = "Keep Me";
    state.form.value.ingredients = ["flour"];
    state.form.value.steps = ["mix"];

    await state.saveRecipe();

    expect(state.showForm.value).toBe(true);
    expect(state.form.value.title).toBe("Keep Me");
  });

  it("closes form, resets input, and reloads when saveRecipe succeeds", async () => {
    vi.mocked(api.post).mockResolvedValue({ data: makeRecipe() });
    const state = useRecipes();

    state.openCreate();
    state.form.value.title = "New Soup";
    state.form.value.ingredients = ["water"];
    state.form.value.steps = ["boil"];

    await state.saveRecipe();

    expect(state.showForm.value).toBe(false);
    expect(state.form.value.title).toBe("");
    expect(api.get).toHaveBeenCalledWith("/tools/recipes", expect.anything());
  });

  it("keeps confirm dialog open when confirmDelete fails, and closes it on success", async () => {
    const recipe = makeRecipe({ id: 7 });
    const state = useRecipes();

    vi.mocked(api.delete).mockRejectedValueOnce(new Error("boom"));
    state.requestDelete(recipe);
    expect(state.showDeleteConfirm.value).toBe(true);

    await state.confirmDelete();
    expect(state.showDeleteConfirm.value).toBe(true);

    vi.mocked(api.delete).mockResolvedValueOnce({ data: undefined });
    await state.confirmDelete();
    expect(state.showDeleteConfirm.value).toBe(false);
    expect(api.get).toHaveBeenCalledWith("/tools/recipes", expect.anything());
  });
});
