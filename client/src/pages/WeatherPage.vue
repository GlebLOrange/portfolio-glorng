<script setup lang="ts">
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import WeatherPanel from "@/components/tools/WeatherPanel.vue";
</script>

<template>
  <ToolPageWrapper
    title="weather"
    slug="weather"
    description="Live forecasts and saved locations powered by Open-Meteo."
    width="full"
    :framed="false"
  >
    <WeatherPanel />
  </ToolPageWrapper>
</template>
