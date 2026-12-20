<script setup lang="ts">
import ListPaginationFooter from "@/components/ui/ListPaginationFooter.vue";

defineProps<{
  total: number;
  page: number;
  totalPages: number;
  hasNextPage: boolean;
  hasPreviousPage: boolean;
  itemLabel?: string;
  ariaLabel?: string;
  loading?: boolean;
  visibleCount?: number;
  countLabel?: string;
  showLeading?: boolean;
  placement?: "top" | "bottom";
}>();

const emit = defineEmits<{ prev: []; next: []; first: []; last: [] }>();
</script>

<template>
  <ListPaginationFooter
    v-bind="$props"
    @prev="emit('prev')"
    @next="emit('next')"
    @first="emit('first')"
    @last="emit('last')"
  >
    <template v-if="$slots.leading" #leading>
      <slot name="leading" />
    </template>
  </ListPaginationFooter>
</template>
