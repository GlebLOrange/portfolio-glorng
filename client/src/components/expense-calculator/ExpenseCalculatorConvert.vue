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
  <Card variant="compact" class="w-full">
    <div class="flex min-w-0 flex-col gap-4">
      <div class="flex w-full items-center gap-2">
        <p class="text-xs text-surface-mid">Live EUR, USD, PLN, and BYN exchange rates.</p>
        <FieldHelp v-if="ratesHelpText" class="ml-auto" :text="ratesHelpText" />
      </div>

      <div
        class="grid w-full min-w-0 grid-cols-1 gap-3 sm:grid-cols-[minmax(0,1fr)_auto_minmax(0,1fr)] sm:items-end"
      >
        <BaseSelect v-model="fromCurrency" label="from" class="w-full">
          <option v-for="c in EXPENSE_CURRENCIES" :key="c" :value="c">{{ c }}</option>
        </BaseSelect>
        <div class="flex justify-center sm:pb-0.5">
          <IconActionButton action="create" aria-label="swap currencies" @click="swapCurrencies">
            <SwapIcon class-name="size-4" />
          </IconActionButton>
        </div>
        <BaseSelect v-model="toCurrency" label="to" class="w-full">
          <option v-for="c in EXPENSE_CURRENCIES" :key="c" :value="c">{{ c }}</option>
        </BaseSelect>
      </div>

      <div
        class="grid w-full min-w-0 grid-cols-1 gap-3 border-t border-surface-border/50 pt-3 sm:grid-cols-2 sm:items-end"
      >
        <BaseInput
          v-model="amount"
          type="number"
          step="0.01"
          min="0.01"
          label="amount"
          :prefix="fromCurrency"
          tip="100.00"
          inputmode="decimal"
          class="min-w-0 w-full"
        />
        <div class="flex min-w-0 flex-col sm:items-end">
          <span class="text-label text-surface-mid">converted ({{ toCurrency }})</span>
          <p
            class="mt-1.5 truncate font-data text-2xl font-bold leading-none text-surface-light"
            role="status"
            aria-live="polite"
            :aria-busy="converting || ratesLoading"
          >
            <span v-if="converted">{{ formatResult(converted) }}</span>
            <span v-else-if="converting || ratesLoading" class="animate-pulse text-surface-mid">
              —
            </span>
            <span v-else class="text-surface-mid">—</span>
          </p>
        </div>
      </div>

      <p v-if="forwardRateLabel" class="font-data text-xs text-surface-mid">
        {{ forwardRateLabel }}
      </p>
      <p v-if="convertError" class="text-xs text-status-error" role="alert">
        {{ convertError }}
      </p>
    </div>
  </Card>
</template>
