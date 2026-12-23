<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    /** `mark` for chrome/favicon scale; `full` for hero and large brand moments. */
    variant?: "mark" | "full";
    /** Tailwind size classes (default h-9 w-auto ≈ 36px mark height). */
    className?: string;
    /** Preserved for caller compatibility; inline SVG needs no network priority hint. */
    priority?: boolean;
  }>(),
  {
    variant: "mark",
    className: "h-9 w-auto",
    priority: false,
  },
);

const tileClass = computed(() => [
  props.className,
  "inline-flex aspect-square shrink-0 items-center justify-center rounded-lg bg-primary text-on-primary",
]);
</script>

<template>
  <span :class="tileClass" aria-hidden="true">
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      width="24"
      height="24"
      fill="none"
      stroke="currentColor"
      stroke-linecap="round"
      stroke-linejoin="round"
      aria-hidden="true"
      focusable="false"
      class="size-[62%]"
    >
      <path
        d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41"
        stroke-width="1.75"
      />
      <path d="M18 12a6 6 0 1 1-1.76-4.24" stroke-width="2.2" />
      <path d="M12 12h6" stroke-width="2.2" />
    </svg>
  </span>
</template>
