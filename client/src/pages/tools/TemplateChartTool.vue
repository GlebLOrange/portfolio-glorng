<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import TemplateChart from "@/components/layout/TemplateChart.vue";
</script>

<template>
  <PageShell
    title="template chart"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'template chart' }]"
    back-to="/tools"
    body-width="full"
    omit-heading
  >
    <TemplateChart />
  </PageShell>
</template>
