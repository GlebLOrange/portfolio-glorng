<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import DbMaintenancePanel from "@/components/tools/DbMaintenancePanel.vue";
</script>

<template>
  <PageShell
    title="db maintenance"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'db maintenance' }]"
    back-to="/tools"
    body-width="column"
    description="run backup, stale check, calendar sync, cleanup, or seed. each finished job emails the operator."
  >
    <DbMaintenancePanel />
  </PageShell>
</template>
