<script setup lang="ts">
import { computed } from "vue";

import EmptyState from "@/components/ui/EmptyState.vue";
import { Card } from "@/components/ui/card";
import WeatherCityTile from "@/components/weather/WeatherCityTile.vue";
import type { GuestWeatherLocation } from "@/composables/useWeatherLocations";
import type { WeatherTempUnit } from "@/constants/weather";
import type { WeatherLocation } from "@/types";

const props = withDefaults(
  defineProps<{
    locations: Array<WeatherLocation | GuestWeatherLocation>;
    activeQuery: string;
    unit?: WeatherTempUnit;
    loading?: boolean;
    seeding?: boolean;
    isDefaultLocation: (loc: WeatherLocation | GuestWeatherLocation) => boolean;
    canSetDefault?: boolean;
  }>(),
  { unit: "C" },
);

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
  <section class="w-full min-w-0">
    <div
      v-if="isBusy"
      class="grid min-w-0 grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3"
      aria-busy="true"
      aria-label="loading cities"
    >
      <Card
        v-for="n in 3"
        :key="n"
        variant="compact"
        class="page-tile page-weather-tile-card !text-left animate-pulse"
      >
        <div class="h-8 w-24 rounded bg-surface-border/60" />
        <div class="mt-2 h-4 w-28 rounded bg-surface-border/40" />
      </Card>
    </div>

    <EmptyState
      v-else-if="locations.length === 0"
      description="No cities yet. Search above to add your first location."
    />

    <div v-else class="grid min-w-0 grid-cols-1 gap-4 sm:grid-cols-2 md:grid-cols-3">
      <WeatherCityTile
        v-for="loc in locations"
        :key="loc.id"
        :query="loc.query"
        :unit="unit"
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
