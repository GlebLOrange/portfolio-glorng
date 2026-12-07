<script setup lang="ts">
import CloseIcon from "@/components/icons/CloseIcon.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";

withDefaults(
  defineProps<{
    /** Accessible name for the icon-only control. */
    ariaLabel?: string;
    disabled?: boolean;
    /** field = in-shell clear (same h-11 square); default header/chrome (h-11). */
    size?: "md" | "field";
  }>(),
  {
    ariaLabel: "close",
    size: "md",
  },
);

defineEmits<{ click: [MouseEvent] }>();
</script>

<template>
  <IconActionButton
    danger
    transparent-idle
    :size="size"
    :aria-label="ariaLabel"
    :disabled="disabled"
    @click="$emit('click', $event)"
  >
    <CloseIcon class-name="size-4 shrink-0" />
  </IconActionButton>
</template>
