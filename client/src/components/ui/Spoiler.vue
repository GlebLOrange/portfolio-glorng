<script setup lang="ts">
import { computed, useAttrs } from "vue";

import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import { pickNativeAttrs } from "@/components/ui/fieldA11y";

defineOptions({ inheritAttrs: false });

withDefaults(
  defineProps<{
    /** Visible summary label. */
    label: string;
    /** Start expanded. */
    open?: boolean;
  }>(),
  { open: false },
);

const attrs = useAttrs();

const rootClass = computed(() => ["spoiler", "w-full", attrs.class]);

const rootAttrs = computed(() => pickNativeAttrs(attrs));
</script>

<template>
  <details v-bind="rootAttrs" :class="rootClass" :style="attrs.style" :open="open || undefined">
    <summary class="spoiler__summary">
      <ChevronIcon class-name="spoiler__chevron size-3.5" />
      <span class="spoiler__label">{{ label }}</span>
    </summary>
    <div class="spoiler__body">
      <slot />
    </div>
  </details>
</template>

<style scoped>
.spoiler {
  width: 100%;
  border-radius: 0.5rem;
  border: 1px solid var(--color-surface-border);
  padding: 0 0.5rem;
  font-size: var(--text-sm, 0.875rem);
  line-height: 1;
  background-color: color-mix(in srgb, var(--color-surface-light) 8%, var(--color-surface-card));
}

.spoiler__summary {
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 0.375rem;
  box-sizing: border-box;
  height: auto;
  min-height: 2.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
  cursor: pointer;
  color: var(--color-surface-sage);
  line-height: 1;
  border-radius: 0.375rem;
  outline: none;
}

.spoiler__summary:focus-visible {
  box-shadow: 0 0 0 2px color-mix(in srgb, var(--color-primary) 50%, transparent);
}

.spoiler__summary::-webkit-details-marker {
  display: none;
}

.spoiler__summary::marker {
  content: none;
  display: none;
}

.spoiler__label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1;
}

.spoiler__chevron {
  flex-shrink: 0;
  transition: transform 0.15s ease;
}

/* Beat ChevronIcon's utility rotate-* transform. */
.spoiler[open] :deep(.spoiler__chevron) {
  transform: rotate(180deg) !important;
}

.spoiler__body {
  min-width: 0;
}
</style>
