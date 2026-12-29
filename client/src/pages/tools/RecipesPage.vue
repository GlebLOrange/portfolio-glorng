<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import RecipesPanel from "@/components/tools/RecipesPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="recipes"
    slug="recipes"
    description="Browse, filter, and organize saved recipes."
    width="full"
  >
    <RecipesPanel />
  </ToolPageWrapper>
</template>
