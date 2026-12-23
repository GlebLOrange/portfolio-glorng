<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import PasswordGeneratorPanel from "@/components/tools/PasswordGeneratorPanel.vue";
</script>

<template>
  <PageShell
    title="password generator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'password generator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ToolCard size="md">
        <PasswordGeneratorPanel />
      </ToolCard>
    </ToolLayout>
  </PageShell>
</template>
