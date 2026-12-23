<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import ItemCard from "@/components/tools/ItemCard.vue";
import WeatherPanel from "@/components/tools/WeatherPanel.vue";
</script>

<template>
  <PageShell
    title="weather"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'weather' }]"
    back-to="/tools"
    body-width="column"
  >
    <ItemCard size="full">
      <WeatherPanel />
    </ItemCard>
  </PageShell>
</template>
