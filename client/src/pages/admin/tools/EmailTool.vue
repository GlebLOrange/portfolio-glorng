<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import EmailPanel from "@/components/tools/EmailPanel.vue";
</script>

<template>
  <PageShell
    title="send email"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'send email' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ToolCard align="stretch" size="lg">
        <EmailPanel />
      </ToolCard>
    </ToolLayout>
  </PageShell>
</template>
