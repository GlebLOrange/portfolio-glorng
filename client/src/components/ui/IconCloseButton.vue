<script setup lang="ts">
import { computed } from "vue";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";

const props = withDefaults(
  defineProps<{
    /** Accessible name for the icon-only control. */
    ariaLabel?: string;
    disabled?: boolean;
    /** field = in-shell clear (same h-11 square); default header/chrome (h-11). */
    size?: "md" | "field";
    /** clear = muted in-field; dismiss = red close (default). */
    intent?: "clear" | "dismiss";
  }>(),
  {
    ariaLabel: "close",
    size: "md",
    intent: "dismiss",
  },
);

defineEmits<{ click: [MouseEvent] }>();

const isClear = computed(() => props.intent === "clear");
</script>

<template>
  <IconActionButton
    :danger="!isClear"
    :transparent-idle="!isClear"
    :neutral="isClear"
    :size="size"
    :aria-label="ariaLabel"
    :disabled="disabled"
    @click="$emit('click', $event)"
  >
    <CloseIcon class-name="size-4 shrink-0" />
  </IconActionButton>
</template>
