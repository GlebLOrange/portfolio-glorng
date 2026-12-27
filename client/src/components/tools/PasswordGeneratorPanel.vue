<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import EyeIcon from "@/components/icons/EyeIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import IconCopyButton from "@/components/ui/IconCopyButton.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useClipboard } from "@/composables/useClipboard";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import type { PasswordGeneratorRequest, PasswordGeneratorResponse } from "@/types";
import { PASSWORD_MIN_LENGTH } from "@/utils/passwordPolicy";

const LENGTH_PRESETS = [12, 16, 24, 32] as const;

const length = ref(Math.max(16, PASSWORD_MIN_LENGTH));
const uppercase = ref(true);
const lowercase = ref(true);
const digits = ref(true);
const symbols = ref(true);
const excludeAmbiguous = ref(false);
const generated = ref("");
/** Default visible so users can verify rules; eye toggles hide for screen-share. */
const showPassword = ref(true);

const { loading, run } = useApiAction();
const { copy } = useClipboard();

const hasCharset = computed(
  () => uppercase.value || lowercase.value || digits.value || symbols.value,
);

const clampedLength = computed(() =>
  Math.min(128, Math.max(PASSWORD_MIN_LENGTH, Number(length.value) || PASSWORD_MIN_LENGTH)),
);

const poolSize = computed(() => {
  let size = 0;
  if (uppercase.value) size += excludeAmbiguous.value ? 24 : 26;
  if (lowercase.value) size += excludeAmbiguous.value ? 25 : 26;
  if (digits.value) size += excludeAmbiguous.value ? 8 : 10;
  if (symbols.value) size += 26;
  return size;
});

const entropyBits = computed(() => {
  if (poolSize.value <= 1) return 0;
  return Math.round(clampedLength.value * Math.log2(poolSize.value));
});

const strengthMeta = computed(() => {
  const bits = entropyBits.value;
  if (bits < 45) {
    return {
      label: "weak",
      segments: 1,
      barClass: "bg-status-error",
      textClass: "text-status-error",
    };
  }
  if (bits < 65) {
    return {
      label: "fair",
      segments: 2,
      barClass: "bg-status-warning",
      textClass: "text-status-warning",
    };
  }
  if (bits < 95) {
    return {
      label: "strong",
      segments: 3,
      barClass: "bg-status-success",
      textClass: "text-status-success",
    };
  }
  return {
    label: "very strong",
    segments: 4,
    barClass: "bg-status-success",
    textClass: "text-status-success",
  };
});

const displayPassword = computed(() => {
  if (!generated.value) return "";
  return showPassword.value ? generated.value : "•".repeat(generated.value.length);
});

const charsetChips = computed(() => [
  {
    key: "upper",
    label: "A–Z",
    title: "uppercase (A-Z)",
    active: uppercase.value,
    toggle: () => {
      uppercase.value = !uppercase.value;
    },
  },
  {
    key: "lower",
    label: "a–z",
    title: "lowercase (a-z)",
    active: lowercase.value,
    toggle: () => {
      lowercase.value = !lowercase.value;
    },
  },
  {
    key: "digits",
    label: "0–9",
    title: "numbers (0-9)",
    active: digits.value,
    toggle: () => {
      digits.value = !digits.value;
    },
  },
  {
    key: "symbols",
    label: "!@#",
    title: "symbols (!@#$…)",
    active: symbols.value,
    toggle: () => {
      symbols.value = !symbols.value;
    },
  },
  {
    key: "ambiguous",
    label: "no 0Ol1I",
    title: "exclude ambiguous (0, O, 1, l, I)",
    active: excludeAmbiguous.value,
    toggle: () => {
      excludeAmbiguous.value = !excludeAmbiguous.value;
    },
  },
]);

/** Forget generated password only — charset options stay as set. */
function clearGenerated(): void {
  generated.value = "";
}

function onPasswordModelUpdate(value: string | number | null | undefined): void {
  if (value === "" || value == null) clearGenerated();
}

function selectLengthPreset(preset: number): void {
  length.value = preset;
}

async function generatePassword(): Promise<void> {
  if (!hasCharset.value) return;
  length.value = clampedLength.value;

  const result = await run(
    () =>
      api.post<PasswordGeneratorResponse>("/tools/password-generator", {
        length: clampedLength.value,
        uppercase: uppercase.value,
        lowercase: lowercase.value,
        digits: digits.value,
        symbols: symbols.value,
        exclude_ambiguous: excludeAmbiguous.value,
      } satisfies PasswordGeneratorRequest),
    { errorFallback: "Failed to generate password" },
  );

  if (result) {
    generated.value = result.data.password;
    showPassword.value = true;
  }
}

onMounted(() => {
  if (!generated.value) void generatePassword();
});
</script>

<template>
  <form class="flex w-full min-w-0 flex-col gap-3" @submit.prevent="generatePassword">
    <div class="flex w-full min-w-0 flex-wrap items-end gap-2">
      <fieldset class="min-w-0 flex-1 border-0 p-0">
        <legend class="mb-1 text-xs font-medium leading-4 text-surface-muted">
          character sets
        </legend>
        <div class="flex min-w-0 flex-wrap items-center gap-1.5">
          <button
            v-for="chip in charsetChips"
            :key="chip.key"
            type="button"
            :title="chip.title"
            :aria-pressed="chip.active"
            :aria-label="chip.title"
            :class="[
              'inline-flex h-11 shrink-0 items-center rounded-lg border px-2.5 font-data text-xs font-medium leading-none transition-colors',
              'focus-visible:outline-none focus-visible:ring-2',
              FOCUS_RING_DEFAULT,
              chip.active
                ? 'border-accent-coral bg-accent-coral/10 text-surface-light'
                : 'border-transparent bg-surface-dark/60 text-surface-mid hover:border-surface-border hover:text-surface-light',
            ]"
            @click="chip.toggle()"
          >
            {{ chip.label }}
          </button>
        </div>
      </fieldset>

      <BaseInput
        v-model.number="length"
        type="number"
        :min="PASSWORD_MIN_LENGTH"
        :max="128"
        :label="`length (${PASSWORD_MIN_LENGTH}–128)`"
        class="w-32 shrink-0"
      />
    </div>

    <div class="flex w-full min-w-0 flex-wrap items-center gap-2">
      <input
        v-model.number="length"
        type="range"
        :min="PASSWORD_MIN_LENGTH"
        max="128"
        aria-label="password length slider"
        class="h-2 min-w-[8rem] flex-1 cursor-pointer accent-accent-coral"
      />
      <div class="flex shrink-0 items-center gap-1" role="group" aria-label="length presets">
        <button
          v-for="preset in LENGTH_PRESETS"
          :key="preset"
          type="button"
          :aria-pressed="clampedLength === preset"
          :class="[
            'inline-flex h-9 min-w-9 items-center justify-center rounded-lg border px-2 font-data text-xs font-medium transition-colors',
            'focus-visible:outline-none focus-visible:ring-2',
            FOCUS_RING_DEFAULT,
            clampedLength === preset
              ? 'border-accent-coral bg-accent-coral/10 text-surface-light'
              : 'border-transparent bg-surface-dark/60 text-surface-mid hover:border-surface-border hover:text-surface-light',
          ]"
          @click="selectLengthPreset(preset)"
        >
          {{ preset }}
        </button>
      </div>
    </div>

    <p v-if="!hasCharset" role="status" class="text-xs text-status-warning">
      select at least one character set to generate a password.
    </p>

    <div v-if="generated" class="flex w-full min-w-0 flex-col gap-2">
      <BaseInput
        :model-value="displayPassword"
        readonly
        compact
        label="generated password"
        placeholder="generated password"
        class="w-full min-w-0 font-data"
        @update:model-value="onPasswordModelUpdate"
      />

      <div
        v-if="hasCharset"
        class="flex flex-col gap-1"
        :aria-label="`password strength: ${strengthMeta.label}, about ${entropyBits} bits of entropy`"
      >
        <div class="flex items-center justify-between text-xs">
          <span class="font-medium" :class="strengthMeta.textClass">
            {{ strengthMeta.label }}
          </span>
          <span class="font-data text-surface-muted tabular-nums">~{{ entropyBits }} bits</span>
        </div>
        <div class="grid grid-cols-4 gap-1" aria-hidden="true">
          <span
            v-for="idx in 4"
            :key="idx"
            class="h-1 rounded-full transition-colors"
            :class="idx <= strengthMeta.segments ? strengthMeta.barClass : 'bg-surface-border/60'"
          />
        </div>
      </div>

      <div class="grid min-w-0 grid-cols-2 gap-1.5">
        <IconActionButton
          action="create"
          transparent-idle
          class="w-full"
          :disabled="!generated"
          :aria-label="showPassword ? 'hide password' : 'show password'"
          @click="showPassword = !showPassword"
        >
          <EyeIcon :off="showPassword" class-name="size-4" />
        </IconActionButton>
        <IconCopyButton quiet class="w-full" :disabled="!generated" @click="copy(generated)" />
      </div>
    </div>

    <BaseButton
      variant="primary"
      type="submit"
      :icon="false"
      class="w-full gap-1.5"
      aria-label="regenerate password"
      :disabled="loading || !hasCharset"
    >
      <RefreshIcon class-name="size-4 shrink-0" />
      <span class="inline-grid justify-items-center">
        <span class="invisible col-start-1 row-start-1" aria-hidden="true">generating…</span>
        <span class="col-start-1 row-start-1">
          {{ loading ? "generating…" : "generate password" }}
        </span>
      </span>
    </BaseButton>
  </form>
</template>
