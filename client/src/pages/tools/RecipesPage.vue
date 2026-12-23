<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import RecipesPanel from "@/components/tools/RecipesPanel.vue";
</script>

<template>
  <PageShell
    title="recipes"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'recipes' }]"
    back-to="/tools"
    body-width="column"
  >
    <RecipesPanel />
  </PageShell>
</template>
