<script setup lang="ts">
import CheckIcon from "@/components/icons/CheckIcon.vue";
import QueueIcon from "@/components/icons/QueueIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import ListPaginationFooter from "@/components/ui/ListPaginationFooter.vue";
import { Card } from "@/components/ui/card";
import { batchLabel } from "@/composables/useDataExtractTool";
import type { ImportBatchSummary, ImportResult, PromoteBatchResult } from "@/types/dataExtract";

defineProps<{
  batchHistory: ImportBatchSummary[];
  batchTotal: number;
  batchPage: number;
  batchTotalPages: number;
  hasNextBatchPage: boolean;
  hasPreviousBatchPage: boolean;
  selectedBatchId: number | null;
  importResult: ImportResult | null;
  importSummary: string;
  selectedBatch: ImportBatchSummary | null;
  canPromoteSelected: boolean;
  promoteResult: PromoteBatchResult | null;
  loading: boolean;
}>();

const emit = defineEmits<{
  refresh: [];
  select: [batchId: number];
  promote: [];
  first: [];
  prev: [];
  next: [];
  last: [];
}>();
</script>

<template>
  <div v-if="batchHistory.length || importResult" class="flex flex-col gap-6">
    <Card v-if="batchHistory.length" variant="compact" class="space-y-3">
      <div class="flex items-center justify-between gap-3">
        <h2 class="text-base font-semibold text-surface-light">recent imports</h2>
        <BaseButton variant="ghost" :icon="false" class="gap-1.5" @click="emit('refresh')">
          <RefreshIcon class-name="size-3.5" />
          refresh
        </BaseButton>
      </div>
      <ListPaginationFooter
        placement="top"
        :total="batchTotal"
        :page="batchPage"
        :total-pages="batchTotalPages"
        :has-next-page="hasNextBatchPage"
        :has-previous-page="hasPreviousBatchPage"
        :loading="loading"
        item-label="batches"
        aria-label="import batches pagination"
        @first="emit('first')"
        @prev="emit('prev')"
        @next="emit('next')"
        @last="emit('last')"
      />
      <ul class="space-y-2">
        <li v-for="batch in batchHistory" :key="batch.id">
          <button
            type="button"
            :class="[
              'inline-flex min-h-11 w-full items-center gap-2 rounded-lg border px-3 py-2 text-left text-sm transition-colors outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50',
              selectedBatchId === batch.id
                ? 'border-accent-coral bg-accent-coral/10 text-surface-light'
                : 'border-transparent bg-surface-dark/60 text-surface-mid hover:border-accent-coral/40 hover:text-surface-light',
            ]"
            :aria-pressed="selectedBatchId === batch.id"
            @click="emit('select', batch.id)"
          >
            <QueueIcon class-name="size-3.5 shrink-0" />
            <span class="min-w-0 truncate">{{ batchLabel(batch) }}</span>
          </button>
        </li>
      </ul>
    </Card>

    <Card v-if="importResult" variant="compact" class="space-y-3">
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 class="text-base font-semibold text-surface-light">import batch</h2>
          <p class="text-sm text-surface-mid">{{ importSummary }}</p>
          <p v-if="importResult.error_count > 0" class="font-data text-xs text-status-warning">
            {{ importResult.error_count }} row(s) failed parsing and were stored with errors.
          </p>
          <p v-if="selectedBatch?.promoted_count" class="mt-1 text-xs text-status-success">
            {{ selectedBatch.promoted_count }} row(s) promoted to embed storage.
          </p>
        </div>
        <BaseButton
          v-if="canPromoteSelected"
          variant="secondary"
          :icon="false"
          class="gap-1.5"
          :disabled="loading"
          @click="emit('promote')"
        >
          <CheckIcon class-name="size-3.5 shrink-0" />
          {{ loading ? "working…" : "promote pipe embed rows" }}
        </BaseButton>
      </div>
      <p v-if="promoteResult" class="text-xs text-surface-mid">
        Promoted {{ promoteResult.promoted }}, skipped {{ promoteResult.skipped }}
        <span v-if="promoteResult.errors.length">, {{ promoteResult.errors.length }} error(s)</span
        >.
      </p>
    </Card>
  </div>
</template>
