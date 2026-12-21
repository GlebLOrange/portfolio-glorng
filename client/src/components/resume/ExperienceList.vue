<script setup lang="ts">
import Spoiler from "@/components/ui/Spoiler.vue";
import type { Experience } from "@/types";

defineProps<{
  experience: Experience[];
}>();

const PROOF_COUNT = 3;
</script>

<template>
  <ol class="m-0 list-none space-y-6 p-0">
    <li
      v-for="(exp, index) in experience"
      :key="`${exp.role}-${exp.company}-${exp.period}`"
      class="cv-print-entry relative min-w-0 border-l border-surface-border pl-6"
    >
      <span
        class="absolute -left-[5px] top-1.5 size-2.5 rounded-full border-2 border-page"
        :class="index === 0 ? 'bg-surface-light' : 'bg-surface-muted'"
        aria-hidden="true"
      />
      <div class="flex flex-col gap-1.5 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4">
        <div class="min-w-0">
          <h3 class="text-base font-semibold text-surface-light">
            {{ exp.role }}
            <span class="font-normal text-surface-muted"> · {{ exp.company }}</span>
          </h3>
        </div>
        <span class="experience-period shrink-0 font-mono text-xs text-surface-muted">
          {{ exp.period }}
        </span>
      </div>

      <p v-if="exp.description" class="mt-2 text-sm leading-relaxed text-surface-muted">
        {{ exp.description }}
      </p>

      <ul v-if="exp.highlights?.length" class="m-0 mt-3 list-none space-y-1.5 p-0">
        <li
          v-for="(highlight, j) in exp.highlights.slice(0, PROOF_COUNT)"
          :key="j"
          class="flex gap-3 text-sm leading-relaxed text-surface-sage"
        >
          <span class="mt-2 size-1.5 shrink-0 rounded-full bg-surface-light" aria-hidden="true" />
          <span>{{ highlight }}</span>
        </li>
      </ul>

      <Spoiler
        v-if="exp.highlights && exp.highlights.length > PROOF_COUNT"
        class="experience-tech-details mt-3"
        :label="`${exp.highlights.length - PROOF_COUNT} more technical details`"
      >
        <ul class="m-0 mt-3 list-none space-y-1.5 p-0">
          <li
            v-for="(highlight, j) in exp.highlights.slice(PROOF_COUNT)"
            :key="j"
            class="flex gap-3 text-sm leading-relaxed text-surface-sage"
          >
            <span class="mt-2 size-1.5 shrink-0 rounded-full bg-surface-light" aria-hidden="true" />
            <span>{{ highlight }}</span>
          </li>
        </ul>
      </Spoiler>
    </li>
  </ol>
</template>
