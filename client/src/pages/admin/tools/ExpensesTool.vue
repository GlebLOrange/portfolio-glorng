<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ExpensesPanel from "@/components/tools/ExpensesPanel.vue";
</script>

<template>
  <PageShell
    title="expenses"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'expenses' }]"
    back-to="/tools"
    body-width="column"
  >
    <ExpensesPanel />
  </PageShell>
</template>
