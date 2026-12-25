<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import DataExtractPanel from "@/components/tools/DataExtractPanel.vue";
</script>

<template>
  <PageShell
    title="data extract"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'data extract' }]"
    back-to="/tools"
    body-width="column"
  >
    <DataExtractPanel />
  </PageShell>
</template>
