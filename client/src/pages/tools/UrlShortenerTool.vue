<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import UrlShortenerPanel from "@/components/tools/UrlShortenerPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="url shortener"
    slug="shortener"
    description="Shorten links and manage your saved redirects."
    width="full"
  >
    <UrlShortenerPanel />
  </ToolPageWrapper>
</template>
