<script setup lang="ts">
import PageShell from "@/components/layout/PageShell.vue";
import LocationIcon from "@/components/icons/LocationIcon.vue";
import WeatherLocationForm from "@/components/weather/WeatherLocationForm.vue";
import WeatherPinnedCitiesRow from "@/components/weather/WeatherPinnedCitiesRow.vue";
import { useActiveWeatherQuery } from "@/composables/useActiveWeatherQuery";
import { useWeatherLocations } from "@/composables/useWeatherLocations";
import { useNotify } from "@/composables/useNotify";

const {
  locations,
  loading,
  seeding,
  isDefaultLocation,
  addLocation,
  removeLocation,
  canAddLocation,
} = useWeatherLocations();
const { activeQuery, setActiveQuery } = useActiveWeatherQuery();
const { toast } = useNotify();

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

function handleSelect(query: string): void {
  setActiveQuery(query);
}
</script>

<template>
  <PageShell
    title="weather"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'weather' }]"
    back-to="/tools"
    body-width="column"
  >
    <section class="page-tool-actions w-full self-stretch">
      <WeatherLocationForm :add-location="handleAdd" :disabled="!canAddLocation">
        <template #heading>
          <LocationIcon class-name="size-4" />
          locations
        </template>
      </WeatherLocationForm>
    </section>

    <WeatherPinnedCitiesRow
      class="w-full self-stretch"
      :locations="locations"
      :active-query="activeQuery"
      :loading="loading"
      :seeding="seeding"
      :is-default-location="isDefaultLocation"
      @select="handleSelect"
      @remove="handleRemove"
    />
  </PageShell>
</template>
