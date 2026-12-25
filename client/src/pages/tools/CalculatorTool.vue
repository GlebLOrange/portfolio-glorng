<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import CalculatorPanel from "@/components/tools/CalculatorPanel.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
</script>

<template>
  <PageShell
    title="calculator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'calculator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ItemCard size="sm">
      <CalculatorPanel />
    </ItemCard>
  </PageShell>
</template>
