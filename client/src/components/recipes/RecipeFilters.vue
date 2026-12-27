<script setup lang="ts">
import { computed } from "vue";

import BaseDropdownMenu from "@/components/ui/BaseDropdownMenu.vue";
import BaseDropdownMenuItem from "@/components/ui/BaseDropdownMenuItem.vue";
import FilterBar from "@/components/ui/FilterBar.vue";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import { RECIPE_SORT_OPTIONS } from "@/constants/recipes";
import type { RecipeSort } from "@/types";

withDefaults(
  defineProps<{
    tags?: string[];
  }>(),
  { tags: () => [] },
);

const search = defineModel<string>("search", { required: true });
const sort = defineModel<RecipeSort>("sort", { required: true });
const tag = defineModel<string>("tag", { default: "" });

const currentSortLabel = computed(
  () => RECIPE_SORT_OPTIONS.find((option) => option.value === sort.value)?.label ?? "sort",
);

function toggleTag(nextTag: string): void {
  tag.value = tag.value === nextTag ? "" : nextTag;
}
</script>

<template>
  <div class="mb-6 flex flex-col gap-3">
    <FilterBar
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
    </FilterBar>

    <div
      v-if="tags.length > 0"
      class="flex flex-wrap items-center gap-1.5"
      role="group"
      aria-label="filter recipes by tag"
    >
      <button
        type="button"
        :aria-pressed="tag === ''"
        :class="[
          'inline-flex h-9 shrink-0 items-center rounded-lg border px-2.5 font-data text-xs font-medium transition-colors',
          'focus-visible:outline-none focus-visible:ring-2',
          FOCUS_RING_DEFAULT,
          tag === ''
            ? 'border-accent-coral bg-accent-coral/10 text-surface-light'
            : 'border-transparent bg-surface-dark/60 text-surface-mid hover:border-surface-border hover:text-surface-light',
        ]"
        @click="tag = ''"
      >
        all
      </button>
      <button
        v-for="item in tags"
        :key="item"
        type="button"
        :aria-pressed="tag === item"
        :class="[
          'inline-flex h-9 shrink-0 items-center rounded-lg border px-2.5 font-data text-xs font-medium transition-colors',
          'focus-visible:outline-none focus-visible:ring-2',
          FOCUS_RING_DEFAULT,
          tag === item
            ? 'border-accent-coral bg-accent-coral/10 text-surface-light'
            : 'border-transparent bg-surface-dark/60 text-surface-mid hover:border-surface-border hover:text-surface-light',
        ]"
        @click="toggleTag(item)"
      >
        #{{ item }}
      </button>
    </div>

    <slot />
  </div>
</template>
