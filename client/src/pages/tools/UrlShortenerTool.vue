<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import UrlShortenerPanel from "@/components/tools/UrlShortenerPanel.vue";
</script>

<template>
  <PageShell
    title="url shortener"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'url shortener' }]"
    back-to="/tools"
    body-width="column"
  >
    <UrlShortenerPanel />
  </PageShell>
</template>
