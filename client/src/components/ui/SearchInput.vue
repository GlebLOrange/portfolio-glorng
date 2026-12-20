<script setup lang="ts">
import { computed, nextTick, ref, useAttrs, useId } from "vue";

import IconCloseButton from "@/components/ui/IconCloseButton.vue";
import SearchIcon from "@/components/icons/SearchIcon.vue";
import { pickNativeAttrs } from "@/components/ui/fieldA11y";
import {
  CONTROL_SIZE,
  FIELD_CLEAR_HIDDEN_CLASS,
  FIELD_CLEAR_SLOT,
  FIELD_SHELL_BG_CLASS,
  FIELD_WRAPPER_CLASS,
} from "@/constants/formClasses";
import { SEARCH_MIN_QUERY_LENGTH } from "@/constants/search";

defineOptions({ inheritAttrs: false });

const model = defineModel<string>({ default: "" });

const props = withDefaults(
  defineProps<{
    id?: string;
    /** In-bar overlay label (decorative); not the accessible name. */
    placeholder?: string;
    /** Accessible name when placeholder is decorative. */
    ariaLabel?: string;
    /** Visible inline label shown inside the leading edge when expanded (or always if non-collapsible). */
    inlineLabel?: string;
    /** HTML minlength hint; search APIs gate at SEARCH_MIN_QUERY_LENGTH. */
    minLength?: number;
    /** Shrink control to content (tool action panels) instead of w-full. */
    autoWidth?: boolean;
    /** Collapse to a left-aligned search-icon button; click expands to full width. */
    collapsible?: boolean;
  }>(),
  {
    collapsible: false,
    minLength: SEARCH_MIN_QUERY_LENGTH,
    autoWidth: false,
  },
);

const attrs = useAttrs();
const fallbackId = useId();
const inputId = computed(() => props.id ?? `search-input-${fallbackId}`);
const overlayId = computed(() => `${inputId.value}-overlay`);
/** Raw length — a space counts as typed so the overlay hides. */
const hasValue = computed(() => model.value.length > 0);
const showOverlay = computed(() => Boolean(props.placeholder) && !hasValue.value);
/** Decorative placeholder is not the accessible name. */
const accessibleName = computed(() => props.ariaLabel || props.inlineLabel || "search");
const showInlineLabel = computed(() => Boolean(props.inlineLabel) && !collapsed.value);
const inputAttrs = computed(() => pickNativeAttrs(attrs));

const inputEl = ref<HTMLInputElement | null>(null);
const expandedState = ref(false);
const collapsed = computed(() => props.collapsible && !expandedState.value && !hasValue.value);

async function expand(): Promise<void> {
  expandedState.value = true;
  await nextTick();
  inputEl.value?.focus();
}

function onFocusOut(event: FocusEvent): void {
  if (!props.collapsible || hasValue.value) return;
  const root = event.currentTarget as HTMLElement | null;
  if (root && event.relatedTarget instanceof Node && root.contains(event.relatedTarget)) return;
  expandedState.value = false;
}

function clear(): void {
  model.value = "";
  if (props.collapsible) void nextTick(() => inputEl.value?.focus());
}
</script>

<template>
  <div
    :class="[
      FIELD_WRAPPER_CLASS,
      CONTROL_SIZE,
      FIELD_SHELL_BG_CLASS,
      'flex items-center overflow-hidden rounded-lg ring-1 ring-inset ring-surface-border transition-colors focus-within:ring-2 focus-within:ring-accent-coral/50',
      props.collapsible
        ? ['search-collapsible', !collapsed && 'is-expanded']
        : props.autoWidth
          ? 'w-auto max-w-full'
          : 'w-full',
      $attrs.class,
    ]"
    @focusout="onFocusOut"
  >
    <button
      v-if="props.collapsible"
      type="button"
      :aria-label="accessibleName"
      :aria-controls="inputId"
      :aria-expanded="!collapsed"
      :class="[
        'relative z-10 inline-flex h-full shrink-0 items-center justify-center text-surface-mid transition-colors hover:text-surface-light focus-visible:outline-none',
        collapsed ? 'w-11' : 'w-9 pl-1',
      ]"
      @click="expand"
    >
      <SearchIcon class-name="size-4" />
    </button>
    <span
      v-else
      class="relative z-10 flex shrink-0 items-center pl-3 text-surface-mid"
      aria-hidden="true"
    >
      <SearchIcon class-name="size-4" />
    </span>
    <label
      v-if="showInlineLabel"
      :for="inputId"
      class="relative z-10 shrink-0 pl-1.5 pr-1 text-xs font-medium text-surface-muted"
    >
      {{ inlineLabel }}:
    </label>
    <div
      :class="[
        'relative z-10 flex h-full min-w-0 flex-1 items-center',
        props.collapsible && 'search-collapsible-body',
        props.collapsible && collapsed && 'pointer-events-none opacity-0',
      ]"
      :aria-hidden="collapsed ? 'true' : undefined"
    >
      <input
        :id="inputId"
        ref="inputEl"
        v-model="model"
        type="search"
        :minlength="minLength"
        :tabindex="collapsed ? -1 : undefined"
        :aria-label="showInlineLabel ? undefined : accessibleName"
        class="search-input-field relative z-10 h-full min-w-0 w-full border-0 bg-transparent py-0 pl-2 pr-1 text-left text-sm text-surface-light outline-none"
        v-bind="inputAttrs"
        @keydown.esc="collapsible && !hasValue ? (expandedState = false) : undefined"
      />
      <span
        v-if="showOverlay"
        :id="overlayId"
        class="pointer-events-none absolute inset-y-0 left-2 right-1 z-0 flex items-center"
        aria-hidden="true"
      >
        <span class="min-w-0 truncate text-sm text-surface-muted">
          {{ placeholder }}
        </span>
      </span>
    </div>
    <!-- Reserved clear slot — always present so overlay/value never shift. -->
    <div
      v-if="!collapsed"
      :class="[FIELD_CLEAR_SLOT, hasValue ? undefined : FIELD_CLEAR_HIDDEN_CLASS]"
    >
      <IconCloseButton
        v-if="hasValue"
        intent="clear"
        size="field"
        aria-label="clear search"
        @mousedown.prevent
        @click="clear"
      />
    </div>
  </div>
</template>

<style scoped>
.search-input-field::-webkit-search-cancel-button,
.search-input-field::-webkit-search-decoration {
  -webkit-appearance: none;
  appearance: none;
}

.search-collapsible {
  flex: 0 0 2.75rem;
  min-width: 2.75rem;
  transition:
    flex-grow 240ms cubic-bezier(0.22, 1, 0.36, 1),
    border-color 150ms ease,
    box-shadow 150ms ease;
}

.search-collapsible.is-expanded {
  flex-grow: 1;
}

.search-collapsible-body {
  transition: opacity 180ms ease;
}

@media (prefers-reduced-motion: reduce) {
  .search-collapsible,
  .search-collapsible-body {
    transition: none;
  }
}
</style>
