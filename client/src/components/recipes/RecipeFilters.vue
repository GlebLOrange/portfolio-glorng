<script setup lang="ts">
import SearchInput from "@/components/ui/SearchInput.vue";

const search = defineModel<string>("search", { required: true });
</script>

<template>
  <div class="mb-6 space-y-4">
    <div class="page-tool-actions mb-0">
      <div class="flex w-full min-w-0 flex-wrap items-center gap-2">
        <SearchInput
          v-model="search"
          collapsible
          class="min-w-0 shrink-0"
          placeholder="search recipes by title, tag…"
          aria-label="search recipes"
        />
        <div v-if="$slots.actions" class="ml-auto w-auto shrink-0">
          <slot name="actions" />
        </div>
      </div>
    </div>
    <slot />
  </div>
</template>
