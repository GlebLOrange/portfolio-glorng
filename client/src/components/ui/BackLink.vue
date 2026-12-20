<script setup lang="ts">
import { computed, useAttrs } from "vue";
import type { RouteLocationRaw } from "vue-router";

import ScrollArrowIcon from "@/components/icons/ScrollArrowIcon.vue";
import { pickNativeAttrs } from "@/components/ui/fieldA11y";
import { iconActionClass } from "@/constants/httpStatusColors";

defineOptions({ inheritAttrs: false });

defineProps<{
  to: RouteLocationRaw;
}>();

const attrs = useAttrs();

function linkClass(isActive: boolean): unknown[] {
  return [iconActionClass("1xx", isActive, { anchor: true }), attrs.class];
}

const nativeAttrs = computed(() => pickNativeAttrs(attrs));
</script>

<template>
  <RouterLink v-slot="{ href, navigate, isActive }" :to="to" custom>
    <a
      :href="href"
      aria-label="back"
      :class="linkClass(isActive)"
      :style="attrs.style"
      v-bind="nativeAttrs"
      @click="navigate($event)"
    >
      <ScrollArrowIcon direction="left" />
    </a>
  </RouterLink>
</template>
