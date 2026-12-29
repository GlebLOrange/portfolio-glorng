<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import FileSharePanel from "@/components/tools/FileSharePanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="file share"
    slug="file-share"
    description="Upload and share temporary files with expiring links."
    width="full"
    :framed="false"
  >
    <FileSharePanel />
  </ToolPageWrapper>
</template>
