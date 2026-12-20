<script setup lang="ts">
import { computed } from "vue";

import BaseDropdownMenu from "@/components/ui/BaseDropdownMenu.vue";
import BaseDropdownMenuItem from "@/components/ui/BaseDropdownMenuItem.vue";
import ListFilterToolbar from "@/components/ui/ListFilterToolbar.vue";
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
    <ListFilterToolbar
      v-model:search="search"
      show-search
      search-placeholder="title, tag…"
      search-aria-label="search recipes"
    >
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
      <template v-if="$slots.actions" #actions>
        <slot name="actions" />
      </template>
    </ListFilterToolbar>
    <slot />
  </div>
</template>
