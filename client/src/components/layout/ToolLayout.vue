<script setup lang="ts">
/**
 * Shared outer shell for tool subpages: centred stack, consistent max width.
 * Put page-specific cards / forms in the default slot.
 */
withDefaults(
  defineProps<{
    /** Outer width. Prefer default (max-w-4xl) for tool forms. */
    width?: "default" | "xl" | "xs";
  }>(),
  { width: "default" },
);
</script>

<template>
  <div
    class="page-tool-actions page-tool-actions-stack mx-auto w-full self-stretch"
    :class="{
      'max-w-4xl': width === 'default',
      'max-w-xl': width === 'xl',
      'max-w-xs': width === 'xs',
    }"
  >
    <slot />
  </div>
</template>
