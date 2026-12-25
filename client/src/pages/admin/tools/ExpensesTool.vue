<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ExpensesPanel from "@/components/tools/ExpensesPanel.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
</script>

<template>
  <PageShell
    title="expenses"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'expenses' }]"
    back-to="/tools"
    body-width="column"
  >
    <ItemCard size="full">
      <ExpensesPanel />
    </ItemCard>
  </PageShell>
</template>
