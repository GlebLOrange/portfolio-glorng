<script setup lang="ts">
import { Card } from "@/components/ui/card";

/**
 * Unified centered workbench card for single-purpose tools.
 * Holds a ~65% shell width (max-w-2xl) with a soft square min-height on desktop
 * so controls anchor to the middle and expand outward, while taller tools grow
 * naturally without clipping.
 */
withDefaults(
  defineProps<{
    /** Inner alignment: "center" for symmetric single-column tools, "stretch" for forms and split grids. */
    align?: "center" | "stretch";
  }>(),
  { align: "center" },
);
</script>

<template>
  <Card
    surface="card"
    padding="none"
    class="mx-auto flex w-full max-w-2xl flex-col justify-center p-6 sm:min-h-[24rem] sm:p-8"
    :class="align === 'center' ? 'items-center' : 'items-stretch'"
  >
    <slot />
  </Card>
</template>
