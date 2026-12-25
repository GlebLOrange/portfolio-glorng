<script setup lang="ts">
import SearchInput from "@/components/ui/SearchInput.vue";
import {
  FILTER_BAR_ACTIONS_CLASS,
  FILTER_BAR_ROW_CLASS,
  FILTER_BAR_SEARCH_FILL_CLASS,
} from "@/constants/filterBar";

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
    /** Accessible label for the trailing actions toolbar region. */
    actionsAriaLabel?: string;
  }>(),
  {
    searchPlaceholder: "search…",
    searchAriaLabel: "search",
    searchInlineLabel: "search",
    showSearch: false,
    collapsibleSearch: true,
    actionsAriaLabel: "list actions",
  },
);

const search = defineModel<string>("search", { default: "" });
</script>

<template>
  <div class="page-tool-actions mb-0">
    <div :class="FILTER_BAR_ROW_CLASS">
      <slot />
      <SearchInput
        v-if="showSearch"
        v-model="search"
        :collapsible="collapsibleSearch"
        :auto-width="!collapsibleSearch"
        :inline-label="searchInlineLabel"
        :class="collapsibleSearch ? 'min-w-0' : FILTER_BAR_SEARCH_FILL_CLASS"
        :placeholder="searchPlaceholder"
        :aria-label="searchAriaLabel"
      />
      <div
        v-if="$slots.actions"
        :class="FILTER_BAR_ACTIONS_CLASS"
        role="toolbar"
        :aria-label="actionsAriaLabel"
      >
        <slot name="actions" />
      </div>
    </div>
  </div>
</template>
