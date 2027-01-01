<script setup lang="ts">
withDefaults(
  defineProps<{
    /** Tailwind size class (default size-4). */
    className?: string;
    filled?: boolean;
  }>(),
  {
    className: "size-4",
    filled: false,
  },
);
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    :fill="filled ? 'currentColor' : 'none'"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    :class="className"
  >
    <polygon
      points="12 3.5 14.7 8.9 20.6 9.8 16.3 14 17.3 19.9 12 17.1 6.7 19.9 7.7 14 3.4 9.8 9.3 8.9 12 3.5"
    />
  </svg>
</template>
