<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, type RouteLocationRaw } from "vue-router";

import BackLink from "@/components/ui/BackLink.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";

const props = withDefaults(
  defineProps<{
    title: string;
    /** Where the title links (auth crumbs). Omit for plain text. */
    titleTo?: RouteLocationRaw;
    maxWidth?: "sm" | "md";
    backTo?: RouteLocationRaw;
    /** Title alignment — left by default. */
    titleAlign?: "left" | "center";
  }>(),
  {
    titleTo: undefined,
    maxWidth: "sm",
    backTo: undefined,
    titleAlign: "left",
  },
);

const showHeaderBack = computed(() => Boolean(props.backTo && props.title));

const titleClass = computed(() => [
  "text-2xl font-bold leading-none text-surface-light outline-none",
  showHeaderBack.value ? "pr-12" : undefined,
  props.titleAlign === "center" ? "text-center" : "text-left",
  props.titleTo
    ? `rounded transition-colors hover:text-accent-coral focus-visible:ring-2 ${FOCUS_RING_DEFAULT}`
    : undefined,
]);
</script>

<template>
  <!-- Same shell width as PageShell / nav; gap under fixed header via page-shell. -->
  <div class="page-shell pb-8 md:pb-10" data-surface="workspace">
    <div
      class="mx-auto flex min-h-[calc(100dvh-8rem)] w-full items-center justify-center py-8"
      :class="maxWidth === 'md' ? 'max-w-md' : 'max-w-sm'"
    >
      <div class="w-full space-y-4">
        <div v-if="title" class="relative flex h-10 items-center justify-center">
          <h1 :class="['w-full', titleClass]">
            <RouterLink v-if="titleTo" :to="titleTo" class="text-inherit no-underline">
              {{ title }}
            </RouterLink>
            <span v-else>{{ title }}</span>
          </h1>
          <BackLink
            v-if="showHeaderBack"
            :to="backTo!"
            class="absolute right-0 top-1/2 -translate-y-1/2"
          />
        </div>
        <slot />
        <p v-if="backTo && !title" class="flex justify-center">
          <BackLink :to="backTo" />
        </p>
      </div>
    </div>
  </div>
</template>
