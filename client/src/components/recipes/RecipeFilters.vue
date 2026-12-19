<script setup lang="ts">
import SearchInput from "@/components/ui/SearchInput.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import { RECIPE_SORT_OPTIONS } from "@/constants/recipes";
import type { RecipeSort } from "@/types";

const search = defineModel<string>("search", { required: true });
const sort = defineModel<RecipeSort>("sort", { required: true });
const tag = defineModel<string>("tag", { required: true });

defineProps<{
  tagOptions: string[];
}>();
</script>

<template>
  <div class="mb-6">
    <div class="page-tool-actions mb-0">
      <div class="mb-4 flex w-full min-w-0 flex-wrap items-center gap-2">
        <SearchInput
          v-model="search"
          collapsible
          class="min-w-0 shrink-0"
          placeholder="search recipes by title, tag…"
          aria-label="search recipes"
        />
        <BaseSelect
          v-model="sort"
          class="w-auto shrink-0"
          compact
          label="sort recipes"
          aria-label="sort recipes"
        >
          <option v-for="option in RECIPE_SORT_OPTIONS" :key="option.value" :value="option.value">
            {{ option.label }}
          </option>
        </BaseSelect>
        <BaseSelect
          v-model="tag"
          class="w-auto min-w-0 shrink-0"
          compact
          label="filter by tag"
          aria-label="filter recipes by tag"
        >
          <option value="">all tags</option>
          <option v-for="tagName in tagOptions" :key="tagName" :value="tagName">
            {{ tagName }}
          </option>
        </BaseSelect>
        <div v-if="$slots.actions" class="ml-auto w-auto shrink-0">
          <slot name="actions" />
        </div>
      </div>
    </div>
    <slot />
  </div>
</template>
