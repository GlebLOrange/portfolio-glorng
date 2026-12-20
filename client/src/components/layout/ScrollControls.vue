<script setup lang="ts">
import ScrollArrowIcon from "@/components/icons/ScrollArrowIcon.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { useNextSectionScroll } from "@/composables/useNextSectionScroll";
import { useScrollProgress } from "@/composables/useScrollProgress";

const { showArrowDown, showToTop } = useScrollProgress();
const { scrollToNextSection, scrollToTop } = useNextSectionScroll();
</script>

<template>
  <!-- Rail matches the content shell; buttons sit in the gutter past the right edge.
       Below 1180px they pin to the viewport edge; page-shell reserves end padding so content is never covered. -->
  <div class="pointer-events-none fixed inset-0 z-30 print:hidden">
    <div class="relative mx-auto h-full w-full max-w-5xl px-6">
      <IconActionButton
        v-if="showToTop"
        action="create"
        type="button"
        class="scroll-rail-end scroll-rail-up pointer-events-auto"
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
        aria-label="Scroll to next section"
        @click="scrollToNextSection"
      >
        <ScrollArrowIcon direction="down" />
      </IconActionButton>
    </div>
  </div>
</template>
