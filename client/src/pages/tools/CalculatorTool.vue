<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import CalculatorPanel from "@/components/tools/CalculatorPanel.vue";
</script>

<template>
  <PageShell
    title="calculator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'calculator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ToolCard size="sm">
        <CalculatorPanel />
      </ToolCard>
    </ToolLayout>
  </PageShell>
</template>
