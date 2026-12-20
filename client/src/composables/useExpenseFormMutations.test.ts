import { computed, ref } from "vue";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { api } from "@/composables/useApi";
import {
  useExpenseFormMutations,
  type ExpenseQuickAddTarget,
} from "@/composables/useExpenseFormMutations";
import type { CurrencyCode } from "@/composables/useExpenseFilters";
import type { Expense } from "@/types";

vi.mock("@/composables/useApi", () => ({
  api: {
    post: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast: vi.fn() }),
}));

function makeExpense(overrides: Partial<Expense> = {}): Expense {
  return {
    id: 42,
    tool_name: "Original SaaS",
    amount: "19.99",
    currency: "USD",
    expense_date: "2026-12-01",
    category: "software",
    notes: "existing",
    created_at: "2026-12-01T00:00:00Z",
    updated_at: "2026-12-01T00:00:00Z",
    ...overrides,
  };
}

function setup() {
  const quickAddRef = ref<ExpenseQuickAddTarget | null>({
    focusEntry: vi.fn(),
    focusSmartText: vi.fn(),
    clearSmartText: vi.fn(),
  });
  const displayCurrency = ref<CurrencyCode>("USD");
  const categoryOptions = computed(() => ["software", "other"]);
  const defaultCategoryName = computed(() => "other");
  const reloadAfterMutation = vi.fn(async () => {});

  return {
    reloadAfterMutation,
    mutations: useExpenseFormMutations({
      quickAddRef,
      switchTab: vi.fn(),
      displayCurrency,
      saveDisplayCurrency: vi.fn(),
      categoryOptions,
      defaultCategoryName,
      reloadAfterMutation,
    }),
  };
}

describe("useExpenseFormMutations", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.mocked(api.post).mockReset();
    vi.mocked(api.put).mockReset();
    vi.mocked(api.delete).mockReset();
  });

  it("resets editingId on closeForm and never lets quickSaveExpense overwrite the edited row", async () => {
    vi.mocked(api.post).mockResolvedValue({ data: {} });
    const { mutations } = setup();

    mutations.openEdit(makeExpense({ id: 42 }));
    expect(mutations.showForm.value).toBe(true);
    expect(mutations.formTitle.value).toBe("edit expense");

    // Simulate dismissing the edit drawer without saving.
    mutations.closeForm();
    expect(mutations.showForm.value).toBe(false);
    expect(mutations.formTitle.value).toBe("new expense");

    mutations.quickAdd.value = {
      product: "Coffee",
      price: "4.50",
      category: "other",
      expense_date: "2026-12-20",
    };
    await mutations.quickSaveExpense();

    expect(api.put).not.toHaveBeenCalled();
    expect(api.post).toHaveBeenCalledWith(
      "/tools/expenses",
      expect.objectContaining({ tool_name: "Coffee", amount: "4.50" }),
    );
  });

  it("saveSmartExpense always POSTs even while an edit drawer is open", async () => {
    vi.mocked(api.post).mockResolvedValue({ data: {} });
    const { mutations } = setup();

    mutations.openEdit(makeExpense({ id: 42 }));

    await mutations.saveSmartExpense({
      tool_name: "Lunch",
      amount: "12.00",
      currency: "USD",
      expense_date: "2026-12-20",
      category: "other",
    });

    expect(api.put).not.toHaveBeenCalled();
    expect(api.post).toHaveBeenCalledWith(
      "/tools/expenses",
      expect.objectContaining({ tool_name: "Lunch", amount: "12.00" }),
    );
  });

  it("saveExpense PUTs the edited id when editing", async () => {
    vi.mocked(api.put).mockResolvedValue({ data: {} });
    const { mutations } = setup();

    mutations.openEdit(makeExpense({ id: 42, tool_name: "Updated SaaS", amount: "29.00" }));
    await mutations.saveExpense();

    expect(api.put).toHaveBeenCalledWith(
      "/tools/expenses/42",
      expect.objectContaining({ tool_name: "Updated SaaS", amount: "29.00" }),
    );
    expect(mutations.showForm.value).toBe(false);
    expect(mutations.formTitle.value).toBe("new expense");
  });
});
