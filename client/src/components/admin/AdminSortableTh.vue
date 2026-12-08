<script setup lang="ts">
import { computed } from "vue";

import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import { ADMIN_SORT_HEADER_BUTTON_CLASS, ADMIN_TH_CLASS } from "@/constants/adminDataTable";

/** Shared sortable column header: aria-sort on th, button with direction arrow. */
const props = withDefaults(
  defineProps<{
    label: string;
    direction: "ascending" | "descending" | "none";
    align?: "left" | "right";
  }>(),
  { align: "left" },
);

const emit = defineEmits<{ sort: [] }>();

const active = computed(() => props.direction !== "none");
const nextLabel = computed(() =>
  props.direction === "ascending"
    ? `sort by ${props.label}, descending`
    : `sort by ${props.label}, ascending`,
);
</script>

<template>
  <th
    :class="[ADMIN_TH_CLASS, align === 'right' ? 'text-right' : 'text-left']"
    scope="col"
    :aria-sort="direction"
  >
    <button
      type="button"
      :class="[
        ADMIN_SORT_HEADER_BUTTON_CLASS,
        align === 'right' ? 'w-full justify-end' : '',
        active ? 'font-medium text-surface-light' : 'text-surface-mid',
      ]"
      :aria-label="nextLabel"
      @click="emit('sort')"
    >
      <span>{{ label }}</span>
      <span
        aria-hidden="true"
        :class="[
          'inline-flex w-3 items-center justify-center',
          active ? 'text-accent-coral' : 'text-surface-muted',
        ]"
      >
        <ChevronIcon
          v-if="direction === 'ascending'"
          :open="true"
          class-name="size-3"
        />
        <ChevronIcon
          v-else-if="direction === 'descending'"
          class-name="size-3"
        />
        <svg
          v-else
          xmlns="http://www.w3.org/2000/svg"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          class="size-3"
        >
          <path d="m7 9 5-5 5 5" />
          <path d="m7 15 5 5 5-5" />
        </svg>
      </span>
    </button>
  </th>
</template>
