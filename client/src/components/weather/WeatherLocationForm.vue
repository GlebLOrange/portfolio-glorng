<script setup lang="ts">
import { computed, ref } from "vue";

import BaseInput from "@/components/ui/BaseInput.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { MIN_WEATHER_QUERY_LENGTH } from "@/constants/weather";

const props = defineProps<{
  addLocation: (query: string) => Promise<void>;
  disabled?: boolean;
}>();

const city = ref("");
const error = ref<string | null>(null);
const saving = ref(false);

const canSubmit = computed(
  () => city.value.trim().length >= MIN_WEATHER_QUERY_LENGTH && !saving.value && !props.disabled,
);

async function submit(): Promise<void> {
  const trimmed = city.value.trim();
  if (trimmed.length < MIN_WEATHER_QUERY_LENGTH) {
    error.value = `Enter at least ${MIN_WEATHER_QUERY_LENGTH} characters`;
    return;
  }
  saving.value = true;
  error.value = null;
  try {
    await props.addLocation(trimmed);
    city.value = "";
  } catch (err) {
    error.value = err instanceof Error ? err.message : "Failed to add location";
  } finally {
    saving.value = false;
  }
}

function clearDraft(): void {
  city.value = "";
  error.value = null;
}
</script>

<template>
  <form
    class="flex w-full min-w-0 flex-col gap-2 sm:flex-row sm:items-start"
    @submit.prevent="submit"
  >
    <BaseInput
      id="weather-city"
      v-model="city"
      compact
      label="location"
      tip="city or lat,lon"
      class="w-full min-w-0 sm:max-w-xs"
      :minlength="MIN_WEATHER_QUERY_LENGTH"
      :error="error ?? undefined"
      @keydown.esc.prevent="clearDraft"
    />
    <ToolbarPillButton
      type="submit"
      action="create"
      class="w-full shrink-0 sm:w-auto"
      aria-label="add location"
      :disabled="!canSubmit"
    >
      {{ saving ? "adding…" : "add" }}
    </ToolbarPillButton>
  </form>
</template>
