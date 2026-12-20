<script setup lang="ts">
import Spoiler from "@/components/ui/Spoiler.vue";
import type { Experience } from "@/types";

defineProps<{
  experience: Experience[];
}>();

const PROOF_COUNT = 3;
</script>

<template>
  <ol class="m-0 list-none divide-y divide-surface-border p-0">
    <li
      v-for="exp in experience"
      :key="`${exp.role}-${exp.company}-${exp.period}`"
      class="cv-print-entry min-w-0 py-6 first:pt-0 last:pb-0"
    >
      <div class="flex flex-col gap-1.5 sm:flex-row sm:items-baseline sm:justify-between sm:gap-4">
        <div class="min-w-0">
          <h3 class="card-title">{{ exp.role }}</h3>
          <p class="mt-0.5 text-sm text-surface-muted">{{ exp.company }}</p>
        </div>
        <span class="experience-period shrink-0 font-mono text-xs text-surface-muted">
          {{ exp.period }}
        </span>
      </div>

      <p v-if="exp.description" class="text-body mt-3">{{ exp.description }}</p>

      <ul v-if="exp.highlights?.length" class="m-0 mt-3 list-none space-y-1.5 p-0">
        <li
          v-for="(highlight, j) in exp.highlights.slice(0, PROOF_COUNT)"
          :key="j"
          class="flex gap-3 text-sm leading-relaxed text-surface-sage"
        >
          <span
            class="mt-2 size-1.5 shrink-0 rounded-full bg-tertiary"
            aria-hidden="true"
          />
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
            <span
              class="mt-2 size-1.5 shrink-0 rounded-full bg-tertiary"
              aria-hidden="true"
            />
            <span>{{ highlight }}</span>
          </li>
        </ul>
      </Spoiler>
    </li>
  </ol>
</template>
