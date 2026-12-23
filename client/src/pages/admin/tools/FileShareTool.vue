<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import FileSharePanel from "@/components/tools/FileSharePanel.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
</script>

<template>
  <PageShell
    title="file share"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'file share' }]"
    back-to="/tools"
    body-width="column"
  >
    <ItemCard size="full">
      <FileSharePanel />
    </ItemCard>
  </PageShell>
</template>
