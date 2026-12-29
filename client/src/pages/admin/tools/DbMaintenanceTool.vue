<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import DbMaintenancePanel from "@/components/tools/DbMaintenancePanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="db maintenance"
    slug="db-maintenance"
    description="Run backup, stale check, calendar sync, cleanup, or seed. Each finished job emails the operator."
    width="lg"
  >
    <DbMaintenancePanel />
  </ToolPageWrapper>
</template>
