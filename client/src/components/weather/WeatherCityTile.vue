<script setup lang="ts">
import { computed } from "vue";

import LocationIcon from "@/components/icons/LocationIcon.vue";
import { Card } from "@/components/ui/card";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import IconCloseButton from "@/components/ui/IconCloseButton.vue";
import WeatherSummaryContent from "@/components/weather/WeatherSummaryContent.vue";
import type { WeatherTempUnit } from "@/constants/weather";

const props = withDefaults(
  defineProps<{
    query: string;
    unit?: WeatherTempUnit;
    removable?: boolean;
    active?: boolean;
    isDefault?: boolean;
    /** Guests can set default via pin; signed-in pin is display-only. */
    canSetDefault?: boolean;
  }>(),
  {
    unit: "C",
    removable: false,
    active: false,
    isDefault: false,
    canSetDefault: false,
  },
);

const emit = defineEmits<{
  select: [];
  remove: [];
  pin: [];
}>();

const cardClass = computed(() =>
  props.active
    ? "page-weather-tile-card h-full !pt-9 !text-left border-accent-coral bg-accent-coral/10"
    : "page-weather-tile-card h-full !pt-9 !text-left",
);

const pinLabel = computed(() =>
  props.isDefault
    ? `${props.query} is the default location`
    : `set ${props.query} as default location`,
);

const removeLabel = computed(() =>
  props.removable ? `remove ${props.query}` : `default location ${props.query} cannot be removed`,
);

function handleRemove(event: MouseEvent): void {
  event.stopPropagation();
  if (!props.removable) {
    return;
  }
  emit("remove");
}

function handlePin(event: MouseEvent): void {
  event.stopPropagation();
  if (!props.canSetDefault || props.isDefault) {
    return;
  }
  emit("pin");
}
</script>

<template>
  <div class="page-tile relative h-full min-w-0 w-full">
    <button
      type="button"
      class="relative block h-full min-w-0 w-full text-left"
      :aria-label="props.active ? `${query} (active city)` : `set ${query} as active city`"
      :aria-current="props.active ? 'true' : undefined"
      :aria-selected="props.active ? true : undefined"
      @click="emit('select')"
    >
      <Card variant="compact" :hoverable="!props.active" :class="cardClass">
        <WeatherSummaryContent
          :query="query"
          :unit="unit"
          align="left"
          dense
          :interactive="!props.active"
        />
      </Card>
    </button>
    <div class="absolute right-1 top-1 z-10 flex items-center gap-2">
      <IconActionButton
        quiet
        transparent-idle
        :selected="props.isDefault"
        :aria-label="pinLabel"
        :disabled="props.isDefault || !props.canSetDefault"
        @click="handlePin"
      >
        <LocationIcon class-name="size-4 shrink-0" />
      </IconActionButton>
      <IconCloseButton
        :aria-label="removeLabel"
        :disabled="!props.removable"
        @click="handleRemove"
      />
    </div>
  </div>
</template>
