<script setup lang="ts">
import { computed } from "vue";

import StatusBadge from "@/components/ui/StatusBadge.vue";
import type { AiCatalogueItem } from "@/constants/aiCatalogue";
import { aiCatalogueStatusClass, formatAiCatalogueMetadata } from "@/utils/aiCatalogue";

const props = defineProps<{
  item: AiCatalogueItem;
}>();

const metadata = computed(() => formatAiCatalogueMetadata(props.item));
const statusClass = computed(() => aiCatalogueStatusClass(props.item.status));
</script>

<template>
  <li class="flex min-h-11 w-full flex-col justify-center gap-0.5 py-2 text-[14px] leading-5">
    <div class="flex flex-wrap items-baseline gap-x-2 gap-y-1">
      <span class="font-semibold text-surface-light">{{ item.name }}</span>
      <StatusBadge class="shrink-0" :label="item.status" :class-name="statusClass" />
    </div>
    <p v-if="item.description" class="text-surface-mid">{{ item.description }}</p>
    <p v-if="metadata" class="break-words text-text-muted">{{ metadata }}</p>
  </li>
</template>
