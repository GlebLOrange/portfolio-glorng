<script setup lang="ts">
import { onMounted, ref } from "vue";

import ExpenseCalculatorPanel from "@/components/expenses/ExpenseCalculatorPanel.vue";
import { fetchExchangeRates } from "@/composables/useExpenseCurrency";
import type { ExchangeRates } from "@/types";

/** Owns converter exchange rates lazily so ExpensesTool does not fetch them on other tabs. */
const exchangeRates = ref<ExchangeRates | null>(null);
const ratesLoading = ref(false);

onMounted(async () => {
  ratesLoading.value = true;
  try {
    exchangeRates.value = await fetchExchangeRates();
  } finally {
    ratesLoading.value = false;
  }
});
</script>

<template>
  <ExpenseCalculatorPanel :exchange-rates="exchangeRates" :rates-loading="ratesLoading" />
</template>
