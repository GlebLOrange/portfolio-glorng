<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import AiChatPanel from "@/components/tools/AiChatPanel.vue";
</script>

<template>
  <PageShell
    title="ai chat"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'ai chat' }]"
    back-to="/tools"
    body-width="full"
  >
    <AiChatPanel />
  </PageShell>
</template>
