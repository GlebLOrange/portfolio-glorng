<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import EmailPanel from "@/components/tools/EmailPanel.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
</script>

<template>
  <PageShell
    title="send email"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'send email' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ItemCard size="lg">
        <EmailPanel />
      </ItemCard>
    </ToolLayout>
  </PageShell>
</template>
