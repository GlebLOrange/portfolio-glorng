<script setup lang="ts">
import { ADMIN_TH_CLASS } from "@/constants/adminDataTable";
import { computed, onMounted } from "vue";

import AdminDataTable from "@/components/admin/AdminDataTable.vue";
import AdminListFooter from "@/components/admin/AdminListFooter.vue";
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue";
import PageShell from "@/components/layout/PageShell.vue";
import RecipeCard from "@/components/recipes/RecipeCard.vue";
import RecipeCookMode from "@/components/recipes/RecipeCookMode.vue";
import RecipeDetailDrawer from "@/components/recipes/RecipeDetailDrawer.vue";
import RecipeFilters from "@/components/recipes/RecipeFilters.vue";
import RecipeFormDrawer from "@/components/recipes/RecipeFormDrawer.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { usePermissions } from "@/composables/usePermissions";
import { useRecipes } from "@/composables/useRecipes";
import { useScrollListFingerprint } from "@/composables/useScrollListFingerprint";
import type { Recipe } from "@/types";

const { can } = usePermissions();
const canWrite = computed(() => can("recipes", "write"));

const {
  recipes,
  recipeTags,
  search,
  tag,
  sort,
  page,
  selectedRecipe,
  drawerOpen,
  showForm,
  showCookMode,
  showDeleteConfirm,
  form,
  listLoading,
  listError,
  detailLoading,
  saving,
  deleting,
  hasNextPage,
  total,
  totalPages,
  hasFilters,
  recipeCountLabel,
  formTitle,
  deleteConfirmMessage,
  loadRecipes,
  loadRecipeTags,
  openDetail,
  closeDetail,
  openCookMode,
  closeCookMode,
  goToPage,
  openCreate,
  openEdit,
  saveRecipe,
  requestDelete,
  cancelDelete,
  confirmDelete,
  tryOpenFromQuery,
} = useRecipes();

useScrollListFingerprint(
  () => `${search.value}:${tag.value}:${sort.value}:${recipes.value.length}`,
);

onMounted(async () => {
  await Promise.all([loadRecipes(), loadRecipeTags()]);
  await tryOpenFromQuery();
});

function clearFilters(): void {
  search.value = "";
  tag.value = "";
}

function openRecipeFromCard(recipeId: number): void {
  void openDetail(recipeId);
}

function openRecipeEdit(recipe: Recipe): void {
  closeDetail();
  openEdit(recipe);
}

function editRecipeFromCard(recipe: Recipe): void {
  openEdit(recipe);
}

const showRecipesPager = computed(
  () => !listLoading.value && !listError.value && (recipes.value.length > 0 || page.value > 1),
);

const emptyDescription = computed(() => {
  if (hasFilters.value) return "no recipes match your filters";
  if (canWrite.value) return "no recipes yet — add your first one to get cooking.";
  return "no recipes yet.";
});
</script>

<template>
  <PageShell
    title="recipes"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'recipes' }]"
    back-to="/tools"
    body-width="column"
  >
    <RecipeFilters
      v-model:search="search"
      v-model:sort="sort"
      v-model:tag="tag"
      :tag-options="recipeTags"
    >
      <template v-if="canWrite" #actions>
        <ToolbarPillButton
          action="create"
          class="w-auto"
          :disabled="listLoading"
          @click="openCreate"
        >
          recipe
        </ToolbarPillButton>
      </template>

      <div
        v-if="listLoading"
        class="flex flex-col gap-1"
        aria-busy="true"
        aria-label="loading recipes"
      >
        <div
          v-for="i in 6"
          :key="i"
          class="box-border w-full rounded-lg border border-transparent bg-surface-card px-2"
        >
          <div class="flex h-10 items-center gap-2">
            <div class="size-6 shrink-0 animate-pulse rounded bg-surface-border/40" />
            <div class="h-3 w-2/3 animate-pulse rounded bg-surface-border/40" />
          </div>
          <div class="mb-1.5 h-3 w-1/2 animate-pulse rounded bg-surface-border/30" />
        </div>
      </div>

      <ErrorState v-else-if="listError" :message="listError" show-retry @retry="loadRecipes" />

      <template v-else-if="recipes.length || page > 1">
        <div v-if="recipes.length" class="w-full min-w-0 self-stretch">
          <AdminDataTable table-label="recipes">
            <template #header>
              <th :class="ADMIN_TH_CLASS" scope="col">title</th>
              <th :class="ADMIN_TH_CLASS" scope="col">meta</th>
              <th :class="[ADMIN_TH_CLASS, 'w-px text-right']" scope="col">actions</th>
            </template>
            <RecipeCard
              v-for="recipe in recipes"
              :key="recipe.id"
              :recipe="recipe"
              :can-write="canWrite"
              @select="openRecipeFromCard"
              @edit="editRecipeFromCard"
              @delete="requestDelete"
            />
          </AdminDataTable>
        </div>
      </template>

      <EmptyState v-else :description="emptyDescription">
        <template v-if="hasFilters" #action>
          <BaseButton variant="ghost" size="sm" class="gap-1.5" @click="clearFilters">
            <CloseIcon class-name="size-4 shrink-0" />
            clear filters
          </BaseButton>
        </template>
      </EmptyState>
    </RecipeFilters>

    <RecipeFormDrawer
      v-if="canWrite"
      :open="showForm"
      :form="form"
      :form-title="formTitle"
      :loading="saving"
      @update:form="form = $event"
      @close="showForm = false"
      @save="saveRecipe"
    />

    <RecipeDetailDrawer
      :open="drawerOpen"
      :recipe="selectedRecipe"
      :loading="detailLoading"
      @close="closeDetail"
      @edit="openRecipeEdit"
      @delete="requestDelete"
      @cook="openCookMode"
    />

    <template #footer>
      <AdminListFooter
        v-if="showRecipesPager"
        :count-label="recipeCountLabel"
        :total="total"
        :page="page"
        :total-pages="totalPages"
        :has-next-page="hasNextPage"
        :has-previous-page="page > 1"
        aria-label="recipes pagination"
        @first="goToPage(1)"
        @prev="goToPage(page - 1)"
        @next="goToPage(page + 1)"
        @last="goToPage(totalPages)"
      />
    </template>

    <RecipeCookMode :recipe="selectedRecipe" :open="showCookMode" @close="closeCookMode" />

    <ConfirmDialog
      v-if="canWrite"
      :open="showDeleteConfirm"
      title="delete recipe"
      :message="deleteConfirmMessage"
      confirm-label="delete"
      loading-label="deleting recipe…"
      :loading="deleting"
      @confirm="confirmDelete"
      @cancel="cancelDelete"
    />
  </PageShell>
</template>
