<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import DataExtractPanel from "@/components/tools/DataExtractPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="data extract"
    slug="data-extract"
    description="Extract structured fields from documents and text."
    width="full"
    :framed="false"
  >
    <DataExtractPanel />
  </ToolPageWrapper>
</template>
