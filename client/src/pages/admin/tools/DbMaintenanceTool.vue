<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import DbMaintenancePanel from "@/components/tools/DbMaintenancePanel.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
</script>

<template>
  <PageShell
    title="db maintenance"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'db maintenance' }]"
    back-to="/tools"
    body-width="column"
    description="run backup, stale check, calendar sync, cleanup, or seed. each finished job emails the operator."
  >
    <ItemCard size="lg">
      <DbMaintenancePanel />
    </ItemCard>
  </PageShell>
</template>
