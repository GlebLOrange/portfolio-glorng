<script setup lang="ts">
import { computed } from "vue";

import DataExtractBatchPanel from "@/components/admin/data-extract/DataExtractBatchPanel.vue";
import DataExtractOptionsPanel from "@/components/admin/data-extract/DataExtractOptionsPanel.vue";
import DataExtractResultPanel from "@/components/admin/data-extract/DataExtractResultPanel.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import DatabaseIcon from "@/components/icons/DatabaseIcon.vue";
import QueueIcon from "@/components/icons/QueueIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import CollapsibleUsageGuide from "@/components/ui/CollapsibleUsageGuide.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import FileDropZone from "@/components/ui/FileDropZone.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { Card } from "@/components/ui/card";
import { useDataExtractTool } from "@/composables/useDataExtractTool";

const ACCEPT_EXTS = ["csv", "tsv", "json", "xml", "txt", "pipe"] as const;
const acceptAttr = ACCEPT_EXTS.map((ext) => `.${ext}`).join(",");
const acceptHint = `${ACCEPT_EXTS.slice(0, -1)
  .map((ext) => ext.toUpperCase())
  .join(", ")}, or ${ACCEPT_EXTS[ACCEPT_EXTS.length - 1].toUpperCase()} · max 10 MB`;

const {
  selectedFile,
  formatChoice,
  profileChoice,
  fieldDelimiter,
  listDelimiter,
  rowTag,
  xmlMode,
  showRawJson,
  result,
  importResult,
  batchHistory,
  batchPage,
  batchTotal,
  batchTotalPages,
  selectedBatchId,
  promoteResult,
  activeTab,
  loading,
  canWrite,
  selectedName,
  selectedBatch,
  canPromoteSelected,
  showXmlOptions,
  showDelimitedOptions,
  hasCustomOptions,
  optionsActiveLabel,
  metaSummary,
  importSummary,
  tableColumns,
  tableRows,
  resultJson,
  hasNextBatchPage,
  hasPreviousBatchPage,
  loadBatchHistory,
  goToBatchPage,
  loadBatchDetail,
  promoteSelectedBatch,
  selectFile,
  clearFile,
  extractFile,
  importFile,
  copyResult,
  downloadResult,
} = useDataExtractTool();

const SAMPLE_CSV = "name,amount\ncoffee,3.50\nlunch,12.00\n";

const hasFile = computed(() => Boolean(selectedFile.value));
const canExtract = computed(() => hasFile.value && !loading.value);
const canImport = computed(() => hasFile.value && canWrite.value && !loading.value);

const importLockReason = computed(() => {
  if (!canWrite.value) return "Requires data-extract write permission";
  if (!hasFile.value) return "Choose a file first";
  if (loading.value) return "Wait for the current job to finish";
  return "Import the selected file into a DB batch";
});

const extractLockReason = computed(() => {
  if (!hasFile.value) return "Choose a file first";
  if (loading.value) return "Wait for the current job to finish";
  return "Preview extracted rows in the browser";
});

function loadSampleCsv(): void {
  selectFile(new File([SAMPLE_CSV], "sample.csv", { type: "text/csv" }));
}
</script>

<template>
  <div class="flex w-full min-w-0 flex-col gap-6">
    <p
      v-if="!canWrite"
      class="rounded-lg bg-surface-card px-3 py-2 text-sm text-surface-mid"
      role="status"
    >
      view only — you can preview extracted rows but not import or promote batches
    </p>

    <Card variant="compact" class="w-full space-y-4">
      <div class="flex min-w-0 flex-wrap items-center justify-between gap-2">
        <DataExtractOptionsPanel
          v-model:format-choice="formatChoice"
          v-model:profile-choice="profileChoice"
          v-model:field-delimiter="fieldDelimiter"
          v-model:list-delimiter="listDelimiter"
          v-model:row-tag="rowTag"
          v-model:xml-mode="xmlMode"
          :has-custom-options="hasCustomOptions"
          :options-active-label="optionsActiveLabel"
          :show-delimited-options="showDelimitedOptions"
          :show-xml-options="showXmlOptions"
        />

        <CollapsibleUsageGuide compact title="Expected schemas & DB import">
          <div class="space-y-4 text-sm text-surface-light">
            <p class="text-surface-mid">
              Extract structured rows from CSV, JSON, XML, and delimited files. Import stages rows
              in a DB batch; promote pushes pipe-embed batches into embed storage.
            </p>

            <div>
              <h3 class="mb-2 font-bold text-accent-coral">Formats</h3>
              <p class="text-surface-mid">
                Accepted types are listed on the drop zone. Use options to override auto format
                detection, delimiters, and XML row tags.
              </p>
            </div>

            <div>
              <h3 class="mb-2 font-bold text-accent-coral">Workflow</h3>
              <ul class="ml-2 list-inside list-disc space-y-1 text-surface-mid">
                <li>
                  <code class="text-surface-light">extract</code> — preview rows in the browser (no
                  DB write)
                </li>
                <li>
                  <code class="text-surface-light">import to db</code> — stage rows in an import
                  batch (needs write permission)
                </li>
                <li>
                  <code class="text-surface-light">promote</code> — push a staged pipe-embed batch
                  into embed storage
                </li>
              </ul>
            </div>
          </div>
        </CollapsibleUsageGuide>
      </div>

      <FileDropZone
        class="w-full max-w-full"
        aria-label="choose a file to extract"
        :accept="acceptAttr"
        :hint="acceptHint"
        :selected-name="selectedName"
        @select="selectFile"
      >
        <ToolbarPillButton
          v-if="!selectedName"
          action="create"
          type="button"
          class="w-auto"
          @click="loadSampleCsv"
        >
          load sample csv
        </ToolbarPillButton>
      </FileDropZone>

      <div class="flex min-w-0 flex-wrap items-center gap-2">
        <BaseButton
          variant="primary"
          type="button"
          :icon="false"
          class="w-auto gap-1.5"
          :disabled="!canExtract"
          :title="extractLockReason"
          @click="
            activeTab = 'extract';
            void extractFile();
          "
        >
          <QueueIcon class-name="size-4 shrink-0" />
          {{ loading && activeTab === "extract" ? "working…" : "extract" }}
        </BaseButton>

        <BaseButton
          v-if="canWrite"
          variant="secondary"
          type="button"
          :icon="false"
          class="w-auto gap-1.5"
          :disabled="!canImport"
          :title="importLockReason"
          @click="
            activeTab = 'import';
            void importFile();
          "
        >
          <DatabaseIcon class-name="size-4 shrink-0" />
          {{ loading && activeTab === "import" ? "working…" : "import to db" }}
        </BaseButton>

        <BaseButton
          v-if="hasFile"
          variant="ghost"
          type="button"
          :icon="false"
          class="ml-auto w-auto gap-1.5"
          :disabled="loading"
          @click="clearFile"
        >
          <CloseIcon class-name="size-3.5 shrink-0" />
          clear
        </BaseButton>
      </div>
    </Card>

    <DataExtractBatchPanel
      :batch-history="batchHistory"
      :batch-total="batchTotal"
      :batch-page="batchPage"
      :batch-total-pages="batchTotalPages"
      :has-next-batch-page="hasNextBatchPage"
      :has-previous-batch-page="hasPreviousBatchPage"
      :selected-batch-id="selectedBatchId"
      :import-result="importResult"
      :import-summary="importSummary"
      :selected-batch="selectedBatch"
      :can-promote-selected="canPromoteSelected"
      :promote-result="promoteResult"
      :loading="loading"
      @refresh="loadBatchHistory"
      @select="loadBatchDetail"
      @promote="promoteSelectedBatch"
      @first="goToBatchPage(1)"
      @prev="goToBatchPage(batchPage - 1)"
      @next="goToBatchPage(batchPage + 1)"
      @last="goToBatchPage(batchTotalPages)"
    />

    <DataExtractResultPanel
      v-if="result"
      v-model:show-raw-json="showRawJson"
      :result="result"
      :import-result="importResult"
      :meta-summary="metaSummary"
      :table-columns="tableColumns"
      :table-rows="tableRows"
      :result-json="resultJson"
      @copy="copyResult"
      @download="downloadResult"
    />

    <EmptyState
      v-else
      title="no results yet"
      description="Choose a file or load the sample CSV to preview extracted rows and JSON output."
    />
  </div>
</template>
