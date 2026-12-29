<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import CalculatorPanel from "@/components/tools/CalculatorPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="calculator"
    slug="calculator"
    description="Quick arithmetic and expression evaluation."
    width="sm"
  >
    <CalculatorPanel />
  </ToolPageWrapper>
</template>
