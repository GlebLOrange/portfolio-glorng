<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import HealthCheckerPanel from "@/components/tools/HealthCheckerPanel.vue";
</script>

<template>
  <PageShell
    title="health checker"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'health checker' }]"
    back-to="/tools"
    body-width="column"
    description="Monitor URLs on a schedule — status history stays on this server."
  >
    <HealthCheckerPanel />
  </PageShell>
</template>
