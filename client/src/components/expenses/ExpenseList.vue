<script setup lang="ts">
import AdminSortableTh from "@/components/admin/AdminSortableTh.vue";
import AdminDataTable from "@/components/admin/AdminDataTable.vue";
import ExpenseRow from "@/components/expenses/ExpenseRow.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import { ADMIN_TH_CLASS } from "@/constants/adminDataTable";
import type { CurrencyCode } from "@/composables/useExpenseFilters";
import type { ExpenseSortKey } from "@/composables/useExpenseSort";
import type { ExchangeRates, Expense } from "@/types";

withDefaults(
  defineProps<{
    canWrite?: boolean;
    expenses: Expense[];
    loading: boolean;
    monthLabel: string;
    displayCurrency: CurrencyCode;
    exchangeRates: ExchangeRates | null;
    formatMoney: (amount: string | number, currency: string) => string;
    formatExpenseDate: (iso: string) => string;
    convertAmount: (amount: string, from: CurrencyCode, to: CurrencyCode) => number;
    sortAriaSort: (key: ExpenseSortKey) => "ascending" | "descending" | "none";
  }>(),
  { canWrite: true },
);

const emit = defineEmits<{
  edit: [expense: Expense];
  delete: [id: number];
  duplicate: [expense: Expense];
  sort: [key: ExpenseSortKey];
  smartText: [];
}>();
</script>

<template>
  <ListSkeleton v-if="loading" :rows="5" label="Loading expenses" />

  <AdminDataTable v-else-if="expenses.length > 0" :table-label="`expenses for ${monthLabel}`">
    <template #header>
      <AdminSortableTh
        label="date"
        :direction="sortAriaSort('date')"
        @sort="emit('sort', 'date')"
      />
      <AdminSortableTh
        label="category"
        :direction="sortAriaSort('category')"
        @sort="emit('sort', 'category')"
      />
      <AdminSortableTh
        label="name"
        :direction="sortAriaSort('product')"
        @sort="emit('sort', 'product')"
      />
      <AdminSortableTh
        label="amount"
        align="right"
        :direction="sortAriaSort('amount')"
        @sort="emit('sort', 'amount')"
      />
      <th v-if="canWrite" :class="[ADMIN_TH_CLASS, 'w-px text-right']" scope="col">actions</th>
    </template>

    <ExpenseRow
      v-for="expense in expenses"
      :key="expense.id"
      v-memo="[expense, displayCurrency, exchangeRates, canWrite]"
      :can-write="canWrite"
      :expense="expense"
      :display-currency="displayCurrency"
      :exchange-rates="exchangeRates"
      :format-money="formatMoney"
      :format-expense-date="formatExpenseDate"
      :convert-amount="convertAmount"
      @edit="emit('edit', $event)"
      @delete="emit('delete', $event)"
      @duplicate="emit('duplicate', $event)"
    />
  </AdminDataTable>

  <EmptyState
    v-else
    :title="`no expenses in ${monthLabel || 'this period'}`"
    :description="
      canWrite
        ? 'add from the money tab, or use smart text like 20 coffee'
        : 'no expenses recorded for this period.'
    "
  >
    <template v-if="canWrite" #action>
      <BaseButton variant="primary" size="sm" @click="emit('smartText')">
        try smart text
      </BaseButton>
    </template>
  </EmptyState>
</template>
