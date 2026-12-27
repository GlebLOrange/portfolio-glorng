<script setup lang="ts">
import { computed, onMounted } from "vue";

import BaseButton from "@/components/ui/BaseButton.vue";
import LocationIcon from "@/components/icons/LocationIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import WeatherConditionIcon from "@/components/weather/WeatherConditionIcon.vue";
import { useLiveLocalTime } from "@/composables/useLiveLocalTime";
import { useWeatherConfig } from "@/composables/useWeatherConfig";
import { useWeatherLookup } from "@/composables/useWeatherLookup";
import type { WeatherTempUnit } from "@/constants/weather";
import {
  formatTemp,
  weatherConditionKind,
  weatherIanaTimezone,
  weatherLocationLabel,
  weatherUtcOffsetHours,
} from "@/utils/weather";

const props = withDefaults(
  defineProps<{
    query?: string;
    unit?: WeatherTempUnit;
    interactive?: boolean;
    align?: "left" | "center" | "right";
    dense?: boolean;
  }>(),
  {
    query: "",
    unit: "C",
    interactive: false,
    align: "left",
    dense: false,
  },
);

const isRight = computed(() => props.align === "right");
const isCenter = computed(() => props.align === "center");

const stackClass = computed(() => {
  if (isCenter.value) return "items-center text-center";
  if (isRight.value) return "items-end text-right";
  return "items-start text-left";
});

const skeletonClass = computed(() => {
  if (isCenter.value || isRight.value) return "mx-auto";
  return undefined;
});

const timeClass = computed(() => "text-sm text-surface-mid tabular-nums tracking-tight");

const dateClass = computed(() => "text-xs text-surface-muted");

const temperatureClass = computed(() =>
  props.dense
    ? "font-data text-2xl font-bold leading-none text-accent-coral tabular-nums tracking-tight"
    : "font-data text-3xl sm:text-4xl font-bold leading-none text-accent-coral tabular-nums tracking-tight",
);

const denseRowJustifyClass = computed(() => {
  if (isCenter.value) return "justify-center";
  if (isRight.value) return "justify-end";
  return "justify-start";
});

const conditionsClass = computed(() => {
  const base = "flex items-center gap-1.5 min-w-0 text-sm text-surface-mid";
  return `${base} ${denseRowJustifyClass.value}`;
});

const rootClass = computed(() => [
  "font-data min-w-0",
  props.dense && "flex h-full w-full min-w-0 flex-col",
  props.interactive && "rounded-lg transition-colors",
]);

const { config, fetchConfig } = useWeatherConfig();

const locationRef = computed(() => props.query.trim() || config.value.query);

const { weather, loading, error, refresh } = useWeatherLookup(locationRef);

const locationLabel = computed(() => (weather.value ? weatherLocationLabel(weather.value) : ""));

const currentCondition = computed(() => weather.value?.current_condition?.[0]);

const temperature = computed(() => formatTemp(currentCondition.value?.temp_C, props.unit));
const unitSymbol = computed(() => (props.unit === "F" ? "°F" : "°C"));

const feelsLike = computed(() => {
  const raw = currentCondition.value?.FeelsLikeC;
  if (raw == null || raw.trim() === "") return "";
  return formatTemp(raw, props.unit);
});

const secondaryMetrics = computed(() => {
  const parts: string[] = [];
  if (feelsLike.value && feelsLike.value !== "—") {
    parts.push(`feels ${feelsLike.value}°`);
  }
  const humidity = currentCondition.value?.humidity?.trim();
  if (humidity) {
    parts.push(`${humidity}%`);
  }
  const wind = currentCondition.value?.windspeedKmph?.trim();
  if (wind) {
    parts.push(`${wind} km/h`);
  }
  return parts.join(" · ");
});

const conditionText = computed(() => currentCondition.value?.weatherDesc?.[0]?.value ?? "");

const weatherKind = computed(() =>
  weatherConditionKind(currentCondition.value?.weatherCode, conditionText.value),
);

const conditionsAriaLabel = computed(() => {
  const unitName = props.unit === "F" ? "Fahrenheit" : "Celsius";
  const parts = [`${temperature.value} degrees ${unitName}`, locationLabel.value];
  if (conditionText.value) {
    parts.push(conditionText.value);
  }
  return parts.join(", ");
});

const utcOffset = computed(() => (weather.value ? weatherUtcOffsetHours(weather.value) : null));

const ianaTimezone = computed(() => (weather.value ? weatherIanaTimezone(weather.value) : null));

const { liveTime, liveDate, liveDateTime, liveDateIso } = useLiveLocalTime(
  utcOffset,
  computed(() => "time" as const),
  ianaTimezone,
);

onMounted(async () => {
  await fetchConfig();
});
</script>

<template>
  <div :class="rootClass">
    <div v-if="loading" class="space-y-1.5 animate-pulse" :class="stackClass" aria-busy="true">
      <div class="h-4 w-16 rounded bg-surface-border/40" :class="skeletonClass" />
      <div class="h-3 w-24 rounded bg-surface-border/30" :class="skeletonClass" />
      <div class="h-10 w-20 rounded bg-surface-border/60" :class="skeletonClass" />
      <div class="h-4 w-28 rounded bg-surface-border/40" :class="skeletonClass" />
    </div>

    <div v-else-if="error" class="text-sm space-y-2" :class="stackClass">
      <p class="text-status-error">{{ error }}</p>
      <BaseButton variant="ghost" size="sm" :icon="false" class="gap-1.5" @click="refresh">
        <RefreshIcon class-name="size-3.5" />
        retry
      </BaseButton>
    </div>

    <div
      v-else-if="weather"
      class="flex w-full max-w-full min-w-0 flex-col"
      :class="[stackClass, dense ? 'h-full min-h-0 justify-between gap-1' : 'gap-1']"
    >
      <span class="sr-only">{{ conditionsAriaLabel }}</span>
      <div class="flex min-w-0 flex-col gap-0.5" :class="stackClass">
        <time v-if="liveTime" :datetime="liveDateTime ?? undefined" :class="timeClass">
          {{ liveTime }}
        </time>
        <time v-if="liveDate" :datetime="liveDateIso ?? undefined" :class="dateClass">
          {{ liveDate }}
        </time>
      </div>
      <p :class="temperatureClass" aria-hidden="true">
        <span>{{ temperature }}</span><span
          class="ml-0.5 text-sm font-semibold text-accent-coral/80"
          >{{ unitSymbol }}</span
        >
      </p>
      <template v-if="dense">
        <div class="flex w-full min-w-0 flex-col gap-0.5" :class="stackClass">
          <p
            class="flex max-w-full min-w-0 items-center gap-1.5 text-xs text-surface-mid"
            :class="denseRowJustifyClass"
          >
            <WeatherConditionIcon
              :kind="weatherKind"
              class-name="size-3.5 inline-block align-[-0.125em] shrink-0"
            />
            <span v-if="conditionText" class="truncate">{{ conditionText }}</span>
          </p>
          <p
            v-if="secondaryMetrics"
            class="max-w-full truncate text-[0.7rem] text-surface-muted tabular-nums"
          >
            {{ secondaryMetrics }}
          </p>
          <p
            class="flex max-w-full min-w-0 items-center gap-1 text-xs text-surface-light"
            :class="denseRowJustifyClass"
          >
            <LocationIcon class-name="size-3 shrink-0" />
            <span class="truncate">{{ locationLabel }}</span>
          </p>
        </div>
      </template>
      <p v-else :class="conditionsClass">
        <WeatherConditionIcon
          :kind="weatherKind"
          class-name="size-4 inline-block align-[-0.125em] shrink-0"
        />
        <span v-if="conditionText" class="truncate text-surface-mid">{{ conditionText }}</span>
        <span aria-hidden="true" class="text-surface-muted">·</span>
        <span class="inline-flex min-w-0 items-center gap-1 truncate text-surface-light">
          <LocationIcon class-name="size-3.5 shrink-0" />
          <span class="truncate">{{ locationLabel }}</span>
        </span>
      </p>
    </div>

    <div
      v-else
      class="flex flex-wrap items-center gap-2 text-sm text-surface-mid"
      :class="stackClass"
    >
      weather unavailable.
      <BaseButton variant="ghost" size="sm" :icon="false" class="gap-1.5" @click="refresh">
        <RefreshIcon class-name="size-3.5" />
        retry
      </BaseButton>
    </div>
  </div>
</template>
