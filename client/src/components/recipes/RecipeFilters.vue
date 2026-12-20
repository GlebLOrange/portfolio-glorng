<script setup lang="ts">
import { computed } from "vue";

import BaseDropdownMenu from "@/components/ui/BaseDropdownMenu.vue";
import BaseDropdownMenuItem from "@/components/ui/BaseDropdownMenuItem.vue";
import SearchInput from "@/components/ui/SearchInput.vue";
import { RECIPE_SORT_OPTIONS } from "@/constants/recipes";
import type { RecipeSort } from "@/types";

const search = defineModel<string>("search", { required: true });
const sort = defineModel<RecipeSort>("sort", { required: true });

const currentSortLabel = computed(
  () => RECIPE_SORT_OPTIONS.find((option) => option.value === sort.value)?.label ?? "sort",
);
</script>

<template>
  <div class="mb-6">
    <div class="page-tool-actions mb-0">
      <div class="mb-4 flex w-full min-w-0 flex-wrap items-center gap-2">
        <BaseDropdownMenu aria-label="sort recipes" class="shrink-0">
          <template #trigger>
            <span class="text-surface-muted">sort:</span>
            <span>{{ currentSortLabel }}</span>
          </template>
          <template #default="{ close }">
            <BaseDropdownMenuItem
              v-for="option in RECIPE_SORT_OPTIONS"
              :key="option.value"
              :selected="sort === option.value"
              @select="
                sort = option.value;
                close();
              "
            >
              {{ option.label }}
            </BaseDropdownMenuItem>
          </template>
        </BaseDropdownMenu>
        <SearchInput
          v-model="search"
          collapsible
          inline-label="search"
          class="min-w-0"
          placeholder="title, tag…"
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
