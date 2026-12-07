<script setup lang="ts">
import { computed } from "vue";

import ClockIcon from "@/components/icons/ClockIcon.vue";
import TagIcon from "@/components/icons/TagIcon.vue";
import UsersIcon from "@/components/icons/UsersIcon.vue";
import IconCloseButton from "@/components/ui/IconCloseButton.vue";
import IconEditButton from "@/components/ui/IconEditButton.vue";
import {
  ADMIN_TD_ACTIONS_CLASS,
  ADMIN_TD_CLASS,
  ADMIN_TH_ROW_CLASS,
  ADMIN_TR_CLASS,
} from "@/constants/adminDataTable";
import type { Recipe } from "@/types";
import { formatRecipeTime } from "@/utils/recipe";

const props = defineProps<{
  recipe: Recipe;
  canWrite?: boolean;
}>();

const emit = defineEmits<{
  select: [id: number];
  edit: [recipe: Recipe];
  delete: [recipe: Recipe];
}>();

const prepLabel = computed(() => formatRecipeTime(props.recipe.prep_time));
const cookLabel = computed(() => formatRecipeTime(props.recipe.cook_time));
const firstTag = computed(() => props.recipe.tags[0] ?? "");
const tagsTitle = computed(() => props.recipe.tags.join(", "));

const prepTitle = computed(() => (prepLabel.value ? `Prep time: ${prepLabel.value}` : ""));
const cookTitle = computed(() => (cookLabel.value ? `Cook time: ${cookLabel.value}` : ""));

const recipeMetaTitle = computed(() => {
  const parts: string[] = [];
  if (prepLabel.value) parts.push(`prep ${prepLabel.value}`);
  if (cookLabel.value) parts.push(`cook ${cookLabel.value}`);
  if (props.recipe.servings) parts.push(`${props.recipe.servings} servings`);
  if (props.recipe.tags.length) parts.push(tagsTitle.value);
  return parts.join(" · ");
});

const hasMeta = computed(() => Boolean(recipeMetaTitle.value));
</script>

<template>
  <tr
    :class="[ADMIN_TR_CLASS, 'cursor-pointer']"
    role="button"
    tabindex="0"
    :aria-label="`open recipe ${recipe.title}`"
    @click="emit('select', recipe.id)"
    @keydown.enter.prevent="emit('select', recipe.id)"
    @keydown.space.prevent="emit('select', recipe.id)"
  >
    <th :class="ADMIN_TH_ROW_CLASS" scope="row">
      <button
        type="button"
        class="block w-full truncate text-left text-sm text-surface-light transition-colors hover:text-accent-coral hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
        :title="`Open ${recipe.title}`"
        @click.stop="emit('select', recipe.id)"
      >
        {{ recipe.title }}
      </button>
    </th>
    <td
      :class="[ADMIN_TD_CLASS, 'min-w-0 max-w-[16rem] overflow-hidden text-xs text-surface-mid']"
      :title="recipeMetaTitle || undefined"
    >
      <div v-if="hasMeta" class="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
        <span
          v-if="prepLabel"
          class="inline-flex min-w-0 items-center gap-1"
          :title="prepTitle"
          :aria-label="prepTitle"
        >
          <ClockIcon class-name="size-4 shrink-0" />
          <span class="truncate">prep {{ prepLabel }}</span>
        </span>
        <span
          v-if="cookLabel"
          class="inline-flex min-w-0 items-center gap-1"
          :title="cookTitle"
          :aria-label="cookTitle"
        >
          <ClockIcon class-name="size-4 shrink-0" />
          <span class="truncate">cook {{ cookLabel }}</span>
        </span>
        <span
          v-if="recipe.servings"
          class="inline-flex min-w-0 items-center gap-1"
          :aria-label="`${recipe.servings} servings`"
        >
          <UsersIcon class-name="size-4 shrink-0" />
          <span class="truncate">{{ recipe.servings }}</span>
        </span>
        <span
          v-if="firstTag"
          class="inline-flex min-w-0 max-w-full items-center gap-1"
          :title="tagsTitle"
        >
          <TagIcon class-name="size-4 shrink-0" />
          <span class="truncate">{{ firstTag }}</span>
        </span>
      </div>
      <template v-else>—</template>
    </td>
    <td :class="ADMIN_TD_ACTIONS_CLASS" @click.stop @keydown.stop>
      <div v-if="canWrite" class="flex w-full items-center justify-end gap-0.5">
        <IconEditButton aria-label="edit recipe" @click="emit('edit', recipe)" />
        <IconCloseButton aria-label="delete recipe" @click="emit('delete', recipe)" />
      </div>
    </td>
  </tr>
</template>
