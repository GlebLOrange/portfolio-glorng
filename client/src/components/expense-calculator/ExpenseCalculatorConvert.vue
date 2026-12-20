<script setup lang="ts">
import { computed, onUnmounted, ref, watch } from "vue";

import SwapIcon from "@/components/icons/SwapIcon.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import FieldHelp from "@/components/ui/FieldHelp.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { Card } from "@/components/ui/card";
import { convertCurrency, EXPENSE_CURRENCIES, formatRate } from "@/composables/useExpenseCurrency";
import type { CurrencyCode } from "@/composables/useExpenseFilters";
import type { ExchangeRates } from "@/types";
import { readConverterSnapshot, writeConverterSnapshot } from "@/utils/expenseConverterStorage";
import { formatDate } from "@/utils/format";
import { createLatestGuard } from "@/utils/latestGuard";

const props = defineProps<{
  exchangeRates: ExchangeRates | null;
  ratesLoading: boolean;
}>();

const restored = readConverterSnapshot();
const amount = ref(restored.amount);
const fromCurrency = ref<CurrencyCode>(restored.fromCurrency);
const toCurrency = ref<CurrencyCode>(restored.toCurrency);
const converted = ref<string | null>(null);
const converting = ref(false);
const convertError = ref<string | null>(null);
const ratesUpdatedAt = ref<string | null>(null);
const convertGuard = createLatestGuard();

/** Numbers only — currency sits in the adjacent select. */
function formatResult(value: string): string {
  const num = parseFloat(value);
  if (!Number.isFinite(num)) return "N/A";
  return new Intl.NumberFormat("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

const canConvert = computed(() => {
  const value = parseFloat(amount.value);
  return Number.isFinite(value) && value > 0;
});

const forwardRateLabel = computed(() => {
  if (!props.exchangeRates) return null;
  const rate = formatRate(props.exchangeRates.rates, fromCurrency.value, toCurrency.value);
  if (rate === "N/A") return null;
  return `1 ${fromCurrency.value} = ${rate} ${toCurrency.value}`;
});

const inverseRateLabel = computed(() => {
  if (!props.exchangeRates) return null;
  const rate = formatRate(props.exchangeRates.rates, toCurrency.value, fromCurrency.value);
  if (rate === "N/A") return null;
  return `1 ${toCurrency.value} = ${rate} ${fromCurrency.value}`;
});

/** Pair rates for FieldHelp tip (hidden behind ?). */
const ratesHelpText = computed(() => {
  const lines: string[] = [];
  if (ratesUpdatedAt.value) lines.push(formatDate(ratesUpdatedAt.value));
  if (forwardRateLabel.value) lines.push(forwardRateLabel.value);
  if (inverseRateLabel.value) lines.push(inverseRateLabel.value);
  return lines.join("\n");
});

let convertTimer: ReturnType<typeof setTimeout> | null = null;
let persistTimer: ReturnType<typeof setTimeout> | null = null;

async function runConvert(): Promise<void> {
  if (!canConvert.value) {
    convertGuard.invalidate();
    converted.value = null;
    convertError.value = null;
    converting.value = false;
    return;
  }
  const token = convertGuard.next();
  converting.value = true;
  convertError.value = null;
  try {
    const result = await convertCurrency(
      parseFloat(amount.value),
      fromCurrency.value,
      toCurrency.value,
    );
    if (!convertGuard.isCurrent(token)) return;
    if (result) {
      converted.value = result.converted;
      ratesUpdatedAt.value = result.rates_updated_at;
    } else {
      converted.value = null;
      convertError.value = "unable to convert right now.";
    }
  } catch {
    if (!convertGuard.isCurrent(token)) return;
    converted.value = null;
    convertError.value = "unable to convert right now.";
  } finally {
    if (convertGuard.isCurrent(token)) {
      converting.value = false;
    }
  }
}

function scheduleConvert(): void {
  if (convertTimer) clearTimeout(convertTimer);
  convertTimer = setTimeout(() => {
    void runConvert();
  }, 300);
}

function schedulePersist(): void {
  if (persistTimer) clearTimeout(persistTimer);
  persistTimer = setTimeout(() => {
    writeConverterSnapshot({
      amount: String(amount.value),
      fromCurrency: fromCurrency.value,
      toCurrency: toCurrency.value,
    });
  }, 300);
}

onUnmounted(() => {
  convertGuard.invalidate();
  if (convertTimer) clearTimeout(convertTimer);
  if (persistTimer) clearTimeout(persistTimer);
});

function swapCurrencies(): void {
  const prev = fromCurrency.value;
  fromCurrency.value = toCurrency.value;
  toCurrency.value = prev;
  converted.value = null;
  convertError.value = null;
}

watch(
  [amount, fromCurrency, toCurrency],
  () => {
    scheduleConvert();
    schedulePersist();
  },
  { immediate: true },
);
</script>

<template>
  <Card class="w-full">
    <div class="flex min-w-0 flex-col gap-3">
      <div class="flex w-full items-center gap-1">
        <p class="text-xs text-surface-mid">Live EUR, USD, PLN, and BYN rates.</p>
        <FieldHelp v-if="ratesHelpText" class="ml-auto" :text="ratesHelpText" />
      </div>

      <div
        class="grid w-full min-w-0 grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] items-center gap-x-2 gap-y-2"
      >
        <BaseSelect
          v-model="fromCurrency"
          aria-label="from currency"
          class="w-24 max-w-full justify-self-start"
        >
          <option v-for="c in EXPENSE_CURRENCIES" :key="c" :value="c">{{ c }}</option>
        </BaseSelect>
        <div aria-hidden="true" />
        <BaseSelect
          v-model="toCurrency"
          aria-label="to currency"
          class="w-24 max-w-full justify-self-end"
        >
          <option v-for="c in EXPENSE_CURRENCIES" :key="c" :value="c">{{ c }}</option>
        </BaseSelect>

        <BaseInput
          v-model="amount"
          type="number"
          step="0.01"
          min="0.01"
          tip="100.00"
          aria-label="amount"
          inputmode="decimal"
          class="w-24 justify-self-start"
        />
        <IconActionButton action="create" aria-label="swap currencies" @click="swapCurrencies">
          <SwapIcon class-name="size-4" />
        </IconActionButton>
        <p
          class="justify-self-end text-right font-data text-2xl font-bold leading-none text-surface-mid"
          role="status"
          aria-live="polite"
          :aria-busy="converting || ratesLoading"
        >
          <span v-if="converted">{{ formatResult(converted) }}</span>
          <span v-else-if="converting || ratesLoading" class="animate-pulse">—</span>
          <span v-else>—</span>
        </p>
      </div>
      <p v-if="convertError" class="text-xs text-status-error" role="alert">
        {{ convertError }}
      </p>
    </div>
  </Card>
</template>
