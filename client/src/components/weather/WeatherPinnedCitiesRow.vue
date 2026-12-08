<script setup lang="ts">
import { computed } from "vue";

import EmptyState from "@/components/ui/EmptyState.vue";
import { Card } from "@/components/ui/card";
import WeatherCityTile from "@/components/weather/WeatherCityTile.vue";
import type { GuestWeatherLocation } from "@/composables/useWeatherLocations";
import type { WeatherLocation } from "@/types";

const props = defineProps<{
  locations: Array<WeatherLocation | GuestWeatherLocation>;
  activeQuery: string;
  loading?: boolean;
  seeding?: boolean;
  isDefaultLocation: (loc: WeatherLocation | GuestWeatherLocation) => boolean;
  canSetDefault?: boolean;
}>();

const emit = defineEmits<{
  select: [query: string];
  remove: [id: number | string];
  pin: [query: string];
}>();

const isBusy = computed(() => props.loading || props.seeding);

function isActive(query: string): boolean {
  return query.toLowerCase() === props.activeQuery.toLowerCase();
}
</script>

<template>
  <section class="mx-auto w-full min-w-0 max-w-3xl">
    <div v-if="isBusy" class="page-tool-grid min-w-0" aria-busy="true" aria-label="loading cities">
      <Card
        v-for="n in 3"
        :key="n"
        variant="compact"
        class="page-tile page-weather-tile-card animate-pulse"
      >
        <div class="mx-auto h-8 w-24 rounded bg-surface-border/60" />
        <div class="mx-auto mt-2 h-4 w-28 rounded bg-surface-border/40" />
      </Card>
    </div>

    <EmptyState
      v-else-if="locations.length === 0"
      description="No cities yet. Search above to add your first location."
    />

    <div v-else class="page-tool-grid min-w-0">
      <WeatherCityTile
        v-for="loc in locations"
        :key="loc.id"
        :query="loc.query"
        :active="isActive(loc.query)"
        :is-default="isDefaultLocation(loc)"
        :removable="!isDefaultLocation(loc)"
        :can-set-default="canSetDefault"
        @select="emit('select', loc.query)"
        @remove="emit('remove', loc.id)"
        @pin="emit('pin', loc.query)"
      />
    </div>
  </section>
</template>
