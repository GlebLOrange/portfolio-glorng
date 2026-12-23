<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
import RecipesPanel from "@/components/tools/RecipesPanel.vue";
</script>

<template>
  <PageShell
    title="recipes"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'recipes' }]"
    back-to="/tools"
    body-width="column"
  >
    <ItemCard size="full">
      <RecipesPanel />
    </ItemCard>
  </PageShell>
</template>
