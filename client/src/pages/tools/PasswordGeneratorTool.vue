<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import IconCopyButton from "@/components/ui/IconCopyButton.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useClipboard } from "@/composables/useClipboard";
import { familyBadgeClass } from "@/constants/httpStatusColors";
import { PASSWORD_MIN_LENGTH } from "@/utils/passwordPolicy";

interface PasswordGeneratorResponse {
  password: string;
  length: number;
}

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
    tone: "3xx" as const,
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
      }),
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
  <PageShell
    title="password generator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'password generator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ToolCard>
        <form
          class="mx-auto flex w-full max-w-lg min-w-0 flex-col items-center gap-4"
          @submit.prevent="generatePassword"
        >
          <div class="flex w-full min-w-0 flex-wrap items-end justify-center gap-3">
            <BaseInput
              v-model.number="length"
              type="number"
              :min="PASSWORD_MIN_LENGTH"
              :max="128"
              :label="`length (${PASSWORD_MIN_LENGTH}–128)`"
              class="w-32 shrink-0"
            />

            <fieldset class="min-w-0 border-0 p-0">
              <legend class="mb-1 text-xs font-medium leading-4 text-surface-muted">
                character sets
              </legend>
              <div class="flex min-w-0 flex-wrap items-center justify-center gap-1.5">
                <button
                  v-for="chip in charsetChips"
                  :key="chip.key"
                  type="button"
                  :title="chip.title"
                  :aria-pressed="chip.active"
                  :aria-label="chip.title"
                  :class="[
                    'inline-flex h-11 shrink-0 items-center rounded-lg border px-2 font-data text-xs leading-none transition-colors',
                    'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50',
                    chip.active
                      ? [familyBadgeClass(chip.tone ?? '1xx'), 'ring-1 ring-inset ring-current/35']
                      : 'border-transparent bg-transparent text-surface-mid hover:border-surface-border/50',
                  ]"
                  @click="chip.toggle()"
                >
                  {{ chip.label }}
                </button>
              </div>
            </fieldset>
          </div>

          <div v-if="generated" class="w-full max-w-md min-w-0 space-y-1">
            <BaseInput
              :model-value="displayPassword"
              readonly
              compact
              label="generated password"
              placeholder="generated password"
              class="w-full font-data"
              @update:model-value="onPasswordModelUpdate"
            >
              <template #suffix>
                <IconActionButton
                  action="create"
                  size="field"
                  transparent-idle
                  :disabled="!generated"
                  :aria-label="showPassword ? 'hide password' : 'show password'"
                  @click="showPassword = !showPassword"
                >
                  <EyeIcon :off="showPassword" class-name="size-4" />
                </IconActionButton>
                <IconActionButton
                  action="create"
                  size="field"
                  transparent-idle
                  :disabled="loading || !hasCharset"
                  aria-label="regenerate password"
                  title="regenerate"
                  @click="generatePassword"
                >
                  <RefreshIcon class-name="size-4" />
                </IconActionButton>
                <IconCopyButton
                  size="field"
                  quiet
                  :disabled="!generated"
                  @click="copy(generated)"
                />
              </template>
            </BaseInput>
          </div>

          <BaseButton
            variant="primary"
            type="submit"
            :icon="false"
            class="w-auto min-w-36 shrink-0"
            :disabled="loading || !hasCharset"
          >
            <span class="inline-grid justify-items-center">
              <span class="invisible col-start-1 row-start-1" aria-hidden="true">generating…</span>
              <span class="col-start-1 row-start-1">
                {{ loading ? "generating…" : "generate" }}
              </span>
            </span>
          </BaseButton>
        </form>
      </ToolCard>
    </ToolLayout>
  </PageShell>
</template>
