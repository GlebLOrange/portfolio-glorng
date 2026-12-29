<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import AiChatPanel from "@/components/tools/AiChatPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="ai chat"
    slug="ai-chat"
    description="Interactive AI assistant workspace."
    width="full"
    :framed="false"
  >
    <AiChatPanel />
  </ToolPageWrapper>
</template>
