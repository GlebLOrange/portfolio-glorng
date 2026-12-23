<script setup lang="ts">
import { computed } from "vue";
import { useRoute } from "vue-router";

import ScrollArrowIcon from "@/components/icons/ScrollArrowIcon.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { useNextSectionScroll } from "@/composables/useNextSectionScroll";
import { useScrollProgress } from "@/composables/useScrollProgress";

const route = useRoute();
const { showArrowDown, showToTop } = useScrollProgress();
const { scrollToNextSection, scrollToTop } = useNextSectionScroll();

/** Desktop portfolio parks section pills at the bottom right of the content block. */
const clearSectionDock = computed(() => {
  const path = route.path;
  return path === "/" || path === "/profile" || path.startsWith("/profile/");
});

/** Wide portfolio keeps the scroll buttons 10px past the card column. */
const outsideCards = clearSectionDock;
</script>

<template>
  <!-- Wide portfolio: 10px past the card column, outside the header. -->
  <div class="pointer-events-none fixed inset-0 z-30 print:hidden">
    <div class="relative mx-auto h-full w-full">
      <IconActionButton
        v-if="showToTop"
        action="create"
        type="button"
        class="scroll-rail-end scroll-rail-up pointer-events-auto"
        :class="outsideCards ? 'action-rail-outside' : 'action-rail-outside-header'"
        aria-label="To the top"
        @click="scrollToTop"
      >
        <ScrollArrowIcon direction="up" />
      </IconActionButton>

      <IconActionButton
        v-if="showArrowDown"
        action="create"
        type="button"
        class="scroll-rail-end scroll-rail-down pointer-events-auto"
        :class="{
          'scroll-rail-down-clear-dock': clearSectionDock,
          'action-rail-outside': outsideCards,
          'action-rail-outside-header': !outsideCards,
        }"
        aria-label="Scroll to next section"
        @click="scrollToNextSection"
      >
        <ScrollArrowIcon direction="down" />
      </IconActionButton>
    </div>
  </div>
</template>
