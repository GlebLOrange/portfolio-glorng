<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
import PasswordGeneratorPanel from "@/components/tools/PasswordGeneratorPanel.vue";
</script>

<template>
  <PageShell
    title="password generator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'password generator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ItemCard size="md">
      <PasswordGeneratorPanel />
    </ItemCard>
  </PageShell>
</template>
