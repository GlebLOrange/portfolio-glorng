<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import HealthCheckerPanel from "@/components/tools/HealthCheckerPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="health checker"
    slug="health-checker"
    description="Monitor URLs on a schedule — status history stays on this server."
    width="full"
    :framed="false"
  >
    <HealthCheckerPanel />
  </ToolPageWrapper>
</template>
