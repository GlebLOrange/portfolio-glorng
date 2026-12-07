<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, useSlots } from "vue";

import QuestionIcon from "@/components/icons/QuestionIcon.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { Card } from "@/components/ui/card";

const props = withDefaults(
  defineProps<{
    /** Accessible name + hover helptext for the ? control. */
    title: string;
    /** Icon-only control (e.g. next to a URL field) without the full toolbar row. */
    compact?: boolean;
  }>(),
  { compact: false },
);

const slots = useSlots();
/** Pinned via click; hover opens a transient preview. Both render as an overlay (no reflow). */
const pinned = ref(false);
const hovered = ref(false);
const open = computed(() => pinned.value || hovered.value);
let closeTimer: ReturnType<typeof setTimeout> | null = null;

function clearCloseTimer(): void {
  if (closeTimer !== null) {
    clearTimeout(closeTimer);
    closeTimer = null;
  }
}

function showPreview(): void {
  clearCloseTimer();
  hovered.value = true;
}

function scheduleHidePreview(): void {
  clearCloseTimer();
  closeTimer = setTimeout(() => {
    hovered.value = false;
    closeTimer = null;
  }, 150);
}

function toggle(): void {
  clearCloseTimer();
  pinned.value = !pinned.value;
  if (!pinned.value) hovered.value = false;
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === "Escape" && open.value) {
    pinned.value = false;
    hovered.value = false;
  }
}

onMounted(() => document.addEventListener("keydown", onKeydown));
onBeforeUnmount(() => {
  clearCloseTimer();
  document.removeEventListener("keydown", onKeydown);
});
</script>

<template>
  <div
    class="relative min-w-0"
    :class="compact ? 'inline-flex shrink-0' : 'w-full max-w-full'"
  >
    <div
      v-if="compact"
      class="inline-flex shrink-0"
    >
      <ToolbarPillButton
        action="create"
        :icon="false"
        class="!w-10 !min-w-10 !px-0"
        :aria-label="props.title"
        :title="props.title"
        :aria-expanded="open"
        @click="toggle"
        @mouseenter="showPreview"
        @mouseleave="scheduleHidePreview"
        @focus="showPreview"
        @blur="scheduleHidePreview"
      >
        <QuestionIcon class-name="size-4" />
      </ToolbarPillButton>
    </div>
    <div
      v-else
      class="mb-4 flex w-full min-w-0 flex-wrap items-center justify-between gap-2"
    >
      <div v-if="slots.start" class="min-w-0 flex-1 overflow-hidden">
        <slot name="start" />
      </div>
      <div class="flex shrink-0 items-center gap-2" :class="slots.start ? 'ml-auto' : undefined">
        <slot name="actions" />
        <span class="relative inline-flex shrink-0">
          <ToolbarPillButton
            action="create"
            :icon="false"
            class="!w-10 !min-w-10 !px-0"
            :aria-label="props.title"
            :title="props.title"
            :aria-expanded="open"
            @click="toggle"
            @mouseenter="showPreview"
            @mouseleave="scheduleHidePreview"
            @focus="showPreview"
            @blur="scheduleHidePreview"
          >
            <QuestionIcon class-name="size-4" />
          </ToolbarPillButton>
        </span>
        <slot name="trailing" />
      </div>
    </div>

    <!-- Overlay: absolutely positioned so opening never pushes content below. -->
    <Card
      v-if="open"
      role="dialog"
      :aria-label="props.title"
      class="absolute z-40 max-h-[70vh] overflow-auto break-words shadow-lg [overflow-wrap:anywhere]"
      :class="
        compact
          ? 'right-0 top-full mt-1 w-[min(100vw-2rem,28rem)]'
          : 'left-0 right-0 top-full -mt-2 w-full min-w-0 max-w-full'
      "
      @mouseenter="showPreview"
      @mouseleave="scheduleHidePreview"
      @focusin="showPreview"
      @focusout="scheduleHidePreview"
    >
      <div class="min-w-0 max-w-full">
        <slot />
      </div>
    </Card>
  </div>
</template>
