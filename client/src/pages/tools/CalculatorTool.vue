<script setup lang="ts">
import { computed, ref } from "vue";

import KeyGlyphIcon from "@/components/icons/KeyGlyphIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useNotify } from "@/composables/useNotify";

const entry = ref("0");
const tape = ref("");
const left = ref<string | null>(null);
const operator = ref<string | null>(null);
const justEvaluated = ref(false);
/** True once the user edited the RHS after the last operator (digits / decimal / ±). */
const rhsTyped = ref(false);
const { run: runEval, loading } = useApiAction();
const { toast } = useNotify();

const NUMBER_ROWS: { digits: string[]; op: string }[] = [
  { digits: ["7", "8", "9"], op: "/" },
  { digits: ["4", "5", "6"], op: "*" },
  { digits: ["1", "2", "3"], op: "-" },
];

const EXPR_RE = /^(-?\d+\.?\d*)\s*([+\-*/])\s*(-?\d+\.?\d*)$/;

function isOperator(val: string): boolean {
  return ["+", "-", "*", "/"].includes(val);
}

/** Display-only: integers without .0; non-integers as stable readable decimals. */
function formatDisplay(value: number): string {
  if (!Number.isFinite(value)) return "Error";
  if (Object.is(value, -0) || value === 0) return "0";
  if (Number.isInteger(value)) return String(value);
  return value.toFixed(10).replace(/\.?0+$/, "");
}

const tapeLine = computed(() => tape.value || "\u00a0");

async function evaluatePair(a: string, op: string, b: string): Promise<number | null> {
  const expr = `${a} ${op} ${b}`;
  const match = expr.match(EXPR_RE);
  if (!match) {
    const num = Number(expr);
    return Number.isFinite(num) ? num : null;
  }

  const leftNum = Number(match[1]);
  const rightNum = Number(match[3]);
  if (!Number.isFinite(leftNum) || !Number.isFinite(rightNum)) return null;

  const { data } = await api.post("/tools/calculator", { a: leftNum, b: rightNum, op: match[2] });
  return data.result;
}

function clear(): void {
  entry.value = "0";
  tape.value = "";
  left.value = null;
  operator.value = null;
  justEvaluated.value = false;
  rhsTyped.value = false;
}

function backspace(): void {
  if (justEvaluated.value) {
    clear();
    return;
  }
  if (entry.value.length <= 1 || (entry.value.length === 2 && entry.value.startsWith("-"))) {
    entry.value = "0";
    return;
  }
  entry.value = entry.value.slice(0, -1);
}

function markRhsTyped(): void {
  if (operator.value != null) {
    rhsTyped.value = true;
  }
}

function applyEvalFailure(): void {
  entry.value = "Error";
  left.value = null;
  operator.value = null;
  justEvaluated.value = true;
  rhsTyped.value = false;
}

async function handleEquals(): Promise<void> {
  if (loading.value) return;
  if (left.value == null || operator.value == null) {
    return;
  }
  const a = left.value;
  const op = operator.value;
  const b = entry.value;
  tape.value = `${a} ${op} ${b}`;

  const result = await runEval(() => evaluatePair(a, op, b), {
    errorMessage: "Calculation failed",
  });
  if (result === undefined) {
    applyEvalFailure();
    return;
  }
  if (result === null || !Number.isFinite(result)) {
    toast("Invalid expression", "error");
    applyEvalFailure();
    return;
  }

  entry.value = formatDisplay(result);
  left.value = null;
  operator.value = null;
  justEvaluated.value = true;
  rhsTyped.value = false;
  // ponytail: tape stays after equals until clear / new entry resets it
}

function handleDigit(val: string): void {
  if (justEvaluated.value) {
    entry.value = val;
    tape.value = "";
    justEvaluated.value = false;
    return;
  }
  if (entry.value === "0") {
    entry.value = val;
  } else if (entry.value === "-0") {
    entry.value = `-${val}`;
  } else {
    entry.value += val;
  }
  markRhsTyped();
}

function handleDecimal(): void {
  if (justEvaluated.value) {
    entry.value = "0.";
    tape.value = "";
    justEvaluated.value = false;
    markRhsTyped();
    return;
  }
  if (entry.value.includes(".")) {
    return;
  }
  entry.value += ".";
  markRhsTyped();
}

function toggleSign(): void {
  if (entry.value === "Error") return;
  if (justEvaluated.value) {
    justEvaluated.value = false;
  }
  if (entry.value.startsWith("-")) {
    entry.value = entry.value.slice(1) || "0";
  } else {
    entry.value = `-${entry.value}`;
  }
  markRhsTyped();
}

async function handleOperator(val: string): Promise<void> {
  if (loading.value) return;
  if (entry.value === "Error") {
    clear();
  }

  // Consecutive operators: replace pending op only (no API).
  if (left.value != null && operator.value != null && !rhsTyped.value) {
    operator.value = val;
    tape.value = `${left.value} ${val}`;
    justEvaluated.value = false;
    return;
  }

  // Chain: evaluate pending pair, then set new operator with result as left.
  if (left.value != null && operator.value != null && rhsTyped.value) {
    const a = left.value;
    const op = operator.value;
    const b = entry.value;
    tape.value = `${a} ${op} ${b}`;

    const result = await runEval(() => evaluatePair(a, op, b), {
      errorMessage: "Calculation failed",
    });
    if (result === undefined) {
      applyEvalFailure();
      return;
    }
    if (result === null || !Number.isFinite(result)) {
      toast("Invalid expression", "error");
      applyEvalFailure();
      return;
    }

    const formatted = formatDisplay(result);
    left.value = formatted;
    operator.value = val;
    tape.value = `${formatted} ${val}`;
    entry.value = "0";
    rhsTyped.value = false;
    justEvaluated.value = false;
    return;
  }

  left.value = entry.value;
  operator.value = val;
  tape.value = `${entry.value} ${val}`;
  entry.value = "0";
  rhsTyped.value = false;
  justEvaluated.value = false;
}

async function handleInput(val: string): Promise<void> {
  if (loading.value && (val === "=" || isOperator(val))) {
    return;
  }
  if (val === "=") {
    await handleEquals();
    return;
  }
  if (val === ".") {
    handleDecimal();
    return;
  }
  if (isOperator(val)) {
    await handleOperator(val);
    return;
  }
  handleDigit(val);
}

const OPERATOR_LABELS: Record<string, string> = {
  "/": "divide",
  "*": "multiply",
  "-": "subtract",
  "+": "add",
  "=": "equals",
  ".": "decimal point",
};

function buttonAriaLabel(val: string): string | undefined {
  return OPERATOR_LABELS[val];
}

function onKeypadKeydown(event: KeyboardEvent): void {
  if (event.key === "Escape") {
    event.preventDefault();
    clear();
    return;
  }
  if (
    loading.value &&
    (event.key === "Enter" || event.key === "=" || ["+", "-", "*", "/"].includes(event.key))
  ) {
    event.preventDefault();
    return;
  }
  if (event.key === "Backspace") {
    event.preventDefault();
    backspace();
    return;
  }
  if (event.key === "Enter" || event.key === "=") {
    event.preventDefault();
    void handleInput("=");
    return;
  }
  if (/^[0-9]$/.test(event.key)) {
    event.preventDefault();
    void handleInput(event.key);
    return;
  }
  if (event.key === ".") {
    event.preventDefault();
    void handleInput(".");
    return;
  }
  if (["+", "-", "*", "/"].includes(event.key)) {
    event.preventDefault();
    void handleInput(event.key);
  }
}
</script>

<template>
  <PageShell
    title="calculator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'calculator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ToolCard>
        <div class="mx-auto w-full max-w-sm">
          <div
            class="mb-3 rounded-lg bg-surface-dark px-3 py-2.5 text-right"
            role="status"
            aria-live="polite"
            aria-atomic="true"
          >
            <div class="h-5 text-xs text-surface-mid tabular-nums" aria-hidden="true">
              {{ tapeLine }}
            </div>
            <div class="text-2xl font-bold text-surface-light font-data tabular-nums">
              <span class="sr-only">Result: </span>
              {{ entry }}
            </div>
          </div>

          <!-- Keypad shell owns digit/operator shortcuts; inner keys stay real buttons. -->
          <!-- eslint-disable-next-line vuejs-accessibility/no-static-element-interactions -->
          <div
            class="tool-grid rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
            tabindex="0"
            role="group"
            aria-label="calculator keypad"
            @keydown="onKeypadKeydown"
          >
            <BaseButton
              variant="ghost"
              size="lg"
              type="button"
              class="font-data"
              aria-label="all clear"
              :icon="false"
              @click="clear"
            >
              AC
            </BaseButton>
            <BaseButton
              variant="ghost"
              size="lg"
              type="button"
              class="font-data"
              aria-label="toggle sign"
              :icon="false"
              @click="toggleSign"
            >
              <KeyGlyphIcon glyph="±" class-name="size-5" />
              <span class="sr-only">toggle sign</span>
            </BaseButton>
            <BaseButton
              variant="ghost"
              size="lg"
              type="button"
              class="col-span-2 font-data"
              aria-label="delete"
              :icon="false"
              @click="backspace"
            >
              delete
            </BaseButton>

            <template v-for="row in NUMBER_ROWS" :key="row.op">
              <BaseButton
                v-for="digit in row.digits"
                :key="digit"
                variant="secondary"
                size="lg"
                type="button"
                :aria-label="digit"
                :icon="false"
                @click="handleInput(digit)"
              >
                <KeyGlyphIcon :glyph="digit" class-name="size-5" />
                <span class="sr-only">{{ digit }}</span>
              </BaseButton>
              <BaseButton
                variant="secondary"
                size="lg"
                type="button"
                :disabled="loading"
                :aria-label="buttonAriaLabel(row.op)"
                :icon="false"
                @click="handleInput(row.op)"
              >
                <KeyGlyphIcon :glyph="row.op" class-name="size-5" />
                <span class="sr-only">{{ buttonAriaLabel(row.op) }}</span>
              </BaseButton>
            </template>

            <BaseButton
              variant="secondary"
              size="lg"
              type="button"
              class="col-span-2"
              aria-label="0"
              :icon="false"
              @click="handleInput('0')"
            >
              <KeyGlyphIcon glyph="0" class-name="size-5" />
              <span class="sr-only">0</span>
            </BaseButton>
            <BaseButton
              variant="secondary"
              size="lg"
              type="button"
              :aria-label="buttonAriaLabel('.')"
              :icon="false"
              @click="handleInput('.')"
            >
              <KeyGlyphIcon glyph="." class-name="size-5" />
              <span class="sr-only">decimal point</span>
            </BaseButton>
            <BaseButton
              variant="secondary"
              size="lg"
              type="button"
              :disabled="loading"
              :aria-label="buttonAriaLabel('+')"
              :icon="false"
              @click="handleInput('+')"
            >
              <KeyGlyphIcon glyph="+" class-name="size-5" />
              <span class="sr-only">add</span>
            </BaseButton>

            <BaseButton
              variant="primary"
              size="lg"
              type="button"
              class="col-span-4"
              :disabled="loading"
              :aria-label="buttonAriaLabel('=')"
              :icon="false"
              @click="handleInput('=')"
            >
              <KeyGlyphIcon glyph="=" class-name="size-5" />
              <span class="sr-only">equals</span>
            </BaseButton>
          </div>
        </div>
      </ToolCard>
    </ToolLayout>
  </PageShell>
</template>
