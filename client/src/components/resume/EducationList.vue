<script setup lang="ts">
import type { Education } from "@/types";

defineProps<{
  education: Education[];
}>();
</script>

<template>
  <ol class="m-0 list-none divide-y divide-surface-border p-0">
    <li
      v-for="entry in education"
      :key="`${entry.degree}-${entry.institution}-${entry.period}`"
      class="cv-print-entry py-4 first:pt-0 last:pb-0"
    >
      <div class="mb-1.5 flex flex-col gap-1 sm:flex-row sm:items-baseline sm:justify-between">
        <div class="min-w-0">
          <h3 class="card-title">{{ entry.degree }}</h3>
          <p class="text-sm font-medium text-tertiary">{{ entry.institution }}</p>
        </div>
        <span class="education-period shrink-0 font-mono text-xs text-surface-muted">{{
          entry.period
        }}</span>
      </div>
      <p v-if="entry.description" class="text-body">{{ entry.description }}</p>
    </li>
  </ol>
</template>
