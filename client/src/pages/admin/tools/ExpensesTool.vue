<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import ExpensesPanel from "@/components/tools/ExpensesPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="expenses"
    slug="expenses"
    description="Track spending, categories, and currency conversions."
    width="full"
    :framed="false"
  >
    <ExpensesPanel />
  </ToolPageWrapper>
</template>
