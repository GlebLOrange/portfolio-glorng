<script setup lang="ts">
import SearchInput from "@/components/ui/SearchInput.vue";

withDefaults(
  defineProps<{
    /** Placeholder shown in the search input. */
    searchPlaceholder?: string;
    /** Accessible name for the search input/toggle. */
    searchAriaLabel?: string;
    /** Optional inline label inside the search input. */
    searchInlineLabel?: string;
    /** Show the search control beside the filter dropdowns. */
    showSearch?: boolean;
    /** Collapse search to an icon button that expands on click. */
    collapsibleSearch?: boolean;
    /** Shrink non-collapsible search to content instead of filling the row. */
    searchAutoWidth?: boolean;
    /** Accessible label for the trailing actions toolbar region. */
    actionsAriaLabel?: string;
  }>(),
  {
    searchPlaceholder: "search…",
    searchAriaLabel: "search",
    searchInlineLabel: "search",
    showSearch: false,
    collapsibleSearch: true,
    searchAutoWidth: false,
    actionsAriaLabel: "list actions",
  },
);

const search = defineModel<string>("search", { default: "" });
</script>

<template>
  <div class="page-tool-actions mb-0">
    <div class="mb-4 flex w-full min-w-0 flex-wrap items-center gap-2">
      <slot />
      <SearchInput
        v-if="showSearch"
        v-model="search"
        :collapsible="collapsibleSearch"
        :auto-width="searchAutoWidth"
        :inline-label="searchInlineLabel"
        class="min-w-0"
        :placeholder="searchPlaceholder"
        :aria-label="searchAriaLabel"
      />
      <div
        v-if="$slots.actions"
        class="ml-auto flex w-auto shrink-0 flex-wrap items-center justify-end gap-2"
        role="toolbar"
        :aria-label="actionsAriaLabel"
      >
        <slot name="actions" />
      </div>
    </div>
  </div>
</template>
