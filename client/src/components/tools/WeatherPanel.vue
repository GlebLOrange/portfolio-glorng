<script setup lang="ts">
import { computed } from "vue";

import WeatherLocationForm from "@/components/weather/WeatherLocationForm.vue";
import WeatherPinnedCitiesRow from "@/components/weather/WeatherPinnedCitiesRow.vue";
import { useActiveWeatherQuery } from "@/composables/useActiveWeatherQuery";
import { useLocalStorage } from "@/composables/useLocalStorage";
import { useNotify } from "@/composables/useNotify";
import { useWeatherLocations } from "@/composables/useWeatherLocations";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import { WEATHER_TEMP_UNIT_KEY, type WeatherTempUnit } from "@/constants/weather";

const {
  locations,
  loading,
  seeding,
  isAuthenticated,
  isDefaultLocation,
  addLocation,
  removeLocation,
  setGuestDefaultByQuery,
  canAddLocation,
} = useWeatherLocations();
const { activeQuery, setActiveQuery } = useActiveWeatherQuery();
const { toast } = useNotify();

const storedUnit = useLocalStorage<string>(WEATHER_TEMP_UNIT_KEY, "C");
const unit = computed<WeatherTempUnit>(() => (storedUnit.value === "F" ? "F" : "C"));

function setUnit(next: WeatherTempUnit): void {
  storedUnit.value = next;
}

async function handleAdd(query: string): Promise<void> {
  await addLocation(query);
  toast("location added", "success");
}

async function handleRemove(id: number | string): Promise<void> {
  try {
    await removeLocation(id);
    toast("location removed", "success");
  } catch (err) {
    const message = err instanceof Error ? err.message : "Failed to remove location";
    toast(message, "error");
  }
}

function handlePin(query: string): void {
  if (isAuthenticated.value) {
    return;
  }
  setGuestDefaultByQuery(query);
  toast("default location updated", "success");
}
</script>

<template>
  <div class="flex w-full min-w-0 flex-col gap-6">
    <div class="flex w-full min-w-0 flex-wrap items-start justify-between gap-3">
      <WeatherLocationForm
        class="min-w-0 flex-1"
        :add-location="handleAdd"
        :disabled="!canAddLocation"
      />

      <div class="flex shrink-0 items-center gap-2">
        <span
          v-if="!isAuthenticated"
          class="hidden rounded-md bg-surface-card px-2 py-1 font-data text-xs text-surface-muted sm:inline-block"
        >
          saved in this browser
        </span>
        <div
          class="inline-flex h-11 items-center rounded-xl border border-surface-border bg-surface-card p-1"
          role="group"
          aria-label="temperature unit"
        >
          <button
            type="button"
            :aria-pressed="unit === 'C'"
            :class="[
              'inline-flex h-9 min-w-9 items-center justify-center rounded-lg px-2.5 font-data text-xs font-medium transition-colors',
              'focus-visible:outline-none focus-visible:ring-2',
              FOCUS_RING_DEFAULT,
              unit === 'C'
                ? 'bg-accent-coral text-on-accent'
                : 'text-surface-mid hover:text-surface-light',
            ]"
            @click="setUnit('C')"
          >
            °C
          </button>
          <button
            type="button"
            :aria-pressed="unit === 'F'"
            :class="[
              'inline-flex h-9 min-w-9 items-center justify-center rounded-lg px-2.5 font-data text-xs font-medium transition-colors',
              'focus-visible:outline-none focus-visible:ring-2',
              FOCUS_RING_DEFAULT,
              unit === 'F'
                ? 'bg-accent-coral text-on-accent'
                : 'text-surface-mid hover:text-surface-light',
            ]"
            @click="setUnit('F')"
          >
            °F
          </button>
        </div>
      </div>
    </div>

    <WeatherPinnedCitiesRow
      class="w-full self-stretch"
      :locations="locations"
      :active-query="activeQuery"
      :unit="unit"
      :loading="loading"
      :seeding="seeding"
      :is-default-location="isDefaultLocation"
      :can-set-default="!isAuthenticated"
      @select="setActiveQuery"
      @remove="handleRemove"
      @pin="handlePin"
    />
  </div>
</template>
