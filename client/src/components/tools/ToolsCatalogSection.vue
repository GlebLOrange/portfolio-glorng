<script setup lang="ts">
import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";

const props = withDefaults(
  defineProps<{
    id: string;
    label: string;
    count: number;
    /** Controlled open state when collapsible (mobile collapsed / one-open accordion). */
    open?: boolean;
    /** Singular noun for the screen-reader count (default: tool). */
    countNoun?: string;
    /** When false, render a static section with a hub-style heading (tools page). */
    collapsible?: boolean;
    /** Shrink the section to its content instead of stretching the column. */
    hug?: boolean;
  }>(),
  { countNoun: "tool", open: true, collapsible: true, hug: false },
);

const emit = defineEmits<{
  toggle: [open: boolean];
}>();

const SUMMARY_CLASS = `flex min-h-11 cursor-pointer list-none items-center gap-2 rounded-lg px-3 py-2 outline-none transition-colors motion-reduce:transition-none hover:bg-surface-grid/50 focus-visible:ring-2 ${FOCUS_RING_DEFAULT} [&::-webkit-details-marker]:hidden`;

const DETAILS_CLASS =
  "group scroll-mt-[calc(var(--page-chrome-h,var(--page-chrome-h-fallback))+4.25rem)] rounded-xl border border-transparent bg-surface-card/40 open:bg-surface-card/55";

const SECTION_CLASS =
  "scroll-mt-[calc(var(--page-chrome-h,var(--page-chrome-h-fallback))+4.25rem)] space-y-5";

function countLabel(count: number): string {
  const noun = props.countNoun;
  return count === 1 ? `1 ${noun}` : `${count} ${noun}s`;
}

function onToggle(event: Event): void {
  const el = event.target as HTMLDetailsElement;
  emit("toggle", el.open);
}
</script>

<template>
  <!-- Same visual weight as ToolsHubBoard h2; page h1 lives in PageChrome. -->
  <section v-if="!collapsible" :id="id" :class="SECTION_CLASS" :aria-labelledby="`${id}-heading`">
    <div class="flex items-center gap-3 sm:gap-4">
      <h2
        :id="`${id}-heading`"
        tabindex="-1"
        class="min-w-0 flex-1 truncate text-sm font-semibold text-surface-sage outline-none"
      >
        {{ label }}
      </h2>
      <span class="sr-only">, {{ countLabel(count) }}</span>
    </div>
    <div>
      <slot />
    </div>
  </section>

  <details
    v-else
    :id="id"
    :open="open"
    :class="[DETAILS_CLASS, hug && 'w-max max-w-full']"
    @toggle="onToggle"
  >
    <summary :class="SUMMARY_CLASS">
      <ChevronIcon direction="right" :open="open" class-name="size-3.5 text-surface-mid" />
      <!-- No heading inside <summary> (AT drops/duplicates it); label once, count in the name. -->
      <span class="text-[14px] font-semibold leading-5 text-surface-light" data-section-label>{{
        label
      }}</span>
      <span class="ml-auto text-xs font-medium text-text-muted" aria-hidden="true">{{
        count
      }}</span>
      <span class="sr-only">, {{ countLabel(count) }}</span>
    </summary>
    <div class="border-t border-surface-border/70 px-3 pb-3 pt-3">
      <slot />
    </div>
  </details>
</template>
