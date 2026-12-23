<script setup lang="ts">
import ItemCard from "@/components/tools/ItemCard.vue";

/**
 * Tool-page workbench card. Width follows the tool: compact for calculator,
 * wider for forms. Height grows with content.
 */
withDefaults(
  defineProps<{
    align?: "center" | "stretch";
    size?: "sm" | "md" | "lg" | "full";
  }>(),
  { align: "center", size: undefined },
);
</script>

<template>
  <ItemCard :size="size ?? (align === 'stretch' ? 'lg' : 'md')">
    <div class="flex w-full min-w-0 flex-col items-stretch">
      <slot />
    </div>
  </ItemCard>
</template>
