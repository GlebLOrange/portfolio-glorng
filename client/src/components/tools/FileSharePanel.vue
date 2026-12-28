<script setup lang="ts">
import { computed, onMounted, ref, useTemplateRef } from "vue";

import AdminDataTable from "@/components/admin/AdminDataTable.vue";
import ArchiveIcon from "@/components/icons/ArchiveIcon.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import ConfirmDialog from "@/components/ui/ConfirmDialog.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import FileDropZone from "@/components/ui/FileDropZone.vue";
import IconCloseButton from "@/components/ui/IconCloseButton.vue";
import IconCopyButton from "@/components/ui/IconCopyButton.vue";
import ListPaginationFooter from "@/components/ui/ListPaginationFooter.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import { Card } from "@/components/ui/card";
import {
  ADMIN_ACTIONS_CLASS,
  ADMIN_TD_ACTIONS_CLASS,
  ADMIN_TD_CLASS,
  ADMIN_TD_MUTED_CLASS,
  ADMIN_TH_CLASS,
  ADMIN_TH_ROW_CLASS,
  ADMIN_TR_CLASS,
} from "@/constants/adminDataTable";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import { LIST_PAGE_SIZE } from "@/constants/pagination";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useClipboard } from "@/composables/useClipboard";
import { useNotify } from "@/composables/useNotify";
import { usePermissions } from "@/composables/usePermissions";
import type { PaginatedList, SharedFile } from "@/types";
import { getApiErrorMessage, isHttpStatus } from "@/types/api";
import { formatBytes, formatTimeRemaining } from "@/utils/format";
import { publicUrl } from "@/utils/publicLinks";

const MAX_UPLOAD_BYTES = 100 * 1024 * 1024;
const UPLOAD_HINT = "Max 100 MB · links expire in 24h · scripts and executables blocked";

const { can } = usePermissions();
const canWrite = computed(() => can("file-share", "write"));

const files = ref<SharedFile[]>([]);
const page = ref(1);
const total = ref(0);
const totalPages = ref(0);
const selectedFile = ref<File | null>(null);
const fileError = ref<string | null>(null);
const toolDisabled = ref(false);
const listLoading = ref(false);
const { copy } = useClipboard();
const { toast } = useNotify();
const { loading: uploading, run: runUpload } = useApiAction();
const { run: runDelete } = useApiAction();

const dropZoneRef = useTemplateRef<{ clear: () => void }>("dropZone");

const selectedSummary = computed(() => {
  if (!selectedFile.value) return "";
  return `${selectedFile.value.name} (${formatBytes(selectedFile.value.size)})`;
});

const hasNextPage = computed(() => page.value < totalPages.value);
const hasPreviousPage = computed(() => page.value > 1);

async function loadFiles(): Promise<void> {
  listLoading.value = true;
  try {
    const { data } = await api.get<PaginatedList<SharedFile>>("/tools/file-share", {
      params: { page: page.value, per_page: LIST_PAGE_SIZE },
    });
    toolDisabled.value = false;
    files.value = data.items;
    total.value = data.total;
    totalPages.value = data.pages;
  } catch (err) {
    if (isHttpStatus(err, 404)) {
      toolDisabled.value = true;
      return;
    }
    toast(getApiErrorMessage(err, "Failed to load files"), "error");
  } finally {
    listLoading.value = false;
  }
}

function goToPage(nextPage: number): void {
  if (nextPage < 1) return;
  if (totalPages.value > 0 && nextPage > totalPages.value) return;
  page.value = nextPage;
  void loadFiles();
}

function onSelectFile(file: File): void {
  if (file.size > MAX_UPLOAD_BYTES) {
    selectedFile.value = null;
    dropZoneRef.value?.clear();
    fileError.value = `File exceeds the 100 MB limit (${formatBytes(file.size)}).`;
    return;
  }
  fileError.value = null;
  selectedFile.value = file;
}

function clearSelectedFile(): void {
  selectedFile.value = null;
  fileError.value = null;
  dropZoneRef.value?.clear();
}

async function upload(): Promise<void> {
  if (!selectedFile.value || !canWrite.value) return;
  const file = selectedFile.value;
  const result = await runUpload(
    () => {
      const form = new FormData();
      form.append("file", file);
      return api.post("/tools/file-share", form, {
        headers: { "Content-Type": "multipart/form-data" },
      });
    },
    { successMessage: "File uploaded", errorFallback: "Upload failed" },
  );
  if (result) {
    clearSelectedFile();
    page.value = 1;
    await loadFiles();
  }
}

const deleteTarget = ref<SharedFile | null>(null);

function requestDeleteFile(file: SharedFile): void {
  if (!canWrite.value) return;
  deleteTarget.value = file;
}

async function confirmDeleteFile(): Promise<void> {
  const target = deleteTarget.value;
  if (!target || !canWrite.value) return;
  const result = await runDelete(() => api.delete(`/tools/file-share/${target.id}`), {
    successMessage: "File deleted",
    errorFallback: "Failed to delete file",
  });
  if (result) {
    deleteTarget.value = null;
    await loadFiles();
  }
}

function shareLink(file: SharedFile): string {
  return publicUrl("f", file.code);
}

onMounted(loadFiles);
</script>

<template>
  <div class="flex w-full min-w-0 flex-col gap-6">
    <p
      v-if="toolDisabled"
      class="rounded-lg bg-surface-card px-3 py-2 text-sm text-surface-sage"
      role="status"
    >
      This tool is turned off on this server.
    </p>

    <template v-else>
      <p
        v-if="!canWrite"
        class="rounded-lg bg-surface-card px-3 py-2 text-sm text-surface-mid"
        role="status"
      >
        view only — you can inspect and copy existing share links but not upload or delete files
      </p>

      <Card v-if="canWrite" variant="compact" class="w-full space-y-4">
        <FileDropZone
          ref="dropZone"
          class="w-full"
          aria-label="choose a file to share"
          :hint="UPLOAD_HINT"
          :selected-name="selectedSummary"
          @select="onSelectFile"
        />

        <p v-if="fileError" class="text-xs text-status-error" role="alert">
          {{ fileError }}
        </p>

        <div class="flex min-w-0 flex-wrap items-center gap-2">
          <BaseButton
            variant="primary"
            type="button"
            :icon="false"
            class="w-auto gap-1.5"
            :disabled="uploading || !selectedFile"
            @click="upload"
          >
            <ArchiveIcon class-name="size-4 shrink-0" />
            {{ uploading ? "uploading…" : "upload & share" }}
          </BaseButton>

          <BaseButton
            v-if="selectedFile"
            variant="ghost"
            type="button"
            :icon="false"
            class="ml-auto w-auto gap-1.5"
            :disabled="uploading"
            @click="clearSelectedFile"
          >
            <CloseIcon class-name="size-3.5 shrink-0" />
            clear
          </BaseButton>
        </div>
      </Card>

      <ListSkeleton v-if="listLoading" :rows="4" label="Loading shared files" />

      <Card v-else-if="files.length > 0" variant="compact" class="w-full min-w-0 space-y-3">
        <ListPaginationFooter
          placement="top"
          :total="total"
          :page="page"
          :total-pages="totalPages"
          :has-next-page="hasNextPage"
          :has-previous-page="hasPreviousPage"
          :loading="listLoading"
          item-label="files"
          aria-label="shared files pagination"
          @first="goToPage(1)"
          @prev="goToPage(page - 1)"
          @next="goToPage(page + 1)"
          @last="goToPage(totalPages)"
        />

        <AdminDataTable table-label="shared files">
          <template #header>
            <th :class="ADMIN_TH_CLASS" scope="col">file</th>
            <th :class="ADMIN_TH_CLASS" scope="col">link</th>
            <th :class="ADMIN_TH_CLASS" scope="col">size</th>
            <th :class="[ADMIN_TH_CLASS, 'text-right']" scope="col">downloads</th>
            <th :class="ADMIN_TH_CLASS" scope="col">expires</th>
            <th :class="[ADMIN_TH_CLASS, 'w-px text-right']" scope="col">actions</th>
          </template>
          <tr v-for="f in files" :key="f.id" v-memo="[f, canWrite]" :class="ADMIN_TR_CLASS">
            <th :class="ADMIN_TH_ROW_CLASS" scope="row">
              <p class="truncate text-sm text-surface-light" :title="f.original_filename">
                {{ f.original_filename }}
              </p>
            </th>
            <td :class="ADMIN_TD_CLASS">
              <code
                class="text-link block max-w-[14rem] truncate font-data text-xs"
                :title="shareLink(f)"
              >
                {{ shareLink(f) }}
              </code>
            </td>
            <td :class="[ADMIN_TD_MUTED_CLASS, 'font-data tabular-nums']">
              {{ formatBytes(f.file_size) }}
            </td>
            <td :class="[ADMIN_TD_MUTED_CLASS, 'text-right font-data tabular-nums']">
              {{ f.downloads }}
            </td>
            <td :class="[ADMIN_TD_MUTED_CLASS, 'font-data tabular-nums']">
              {{ formatTimeRemaining(f.expires_at) }}
            </td>
            <td :class="ADMIN_TD_ACTIONS_CLASS">
              <div :class="ADMIN_ACTIONS_CLASS">
                <a
                  :href="shareLink(f)"
                  :download="f.original_filename"
                  :aria-label="`download ${f.original_filename}`"
                  :class="[
                    'inline-grid size-11 shrink-0 place-items-center rounded-md border border-transparent text-surface-mid transition-colors hover:border-accent-coral/40 hover:text-accent-coral outline-none focus-visible:ring-2',
                    FOCUS_RING_DEFAULT,
                  ]"
                >
                  <DownloadIcon class-name="size-4" />
                </a>
                <IconCopyButton
                  :aria-label="`copy link for ${f.original_filename}`"
                  @click="copy(shareLink(f))"
                />
                <IconCloseButton
                  v-if="canWrite"
                  :aria-label="`delete ${f.original_filename}`"
                  @click="requestDeleteFile(f)"
                />
              </div>
            </td>
          </tr>
        </AdminDataTable>
      </Card>

      <EmptyState
        v-else
        title="no shared files"
        :description="
          canWrite
            ? 'upload a file above to get a shareable link that expires in 24h.'
            : 'no shared files available right now.'
        "
      />

      <ConfirmDialog
        :open="deleteTarget !== null"
        title="delete shared file"
        :message="deleteTarget ? `permanently delete ${deleteTarget.original_filename}?` : ''"
        confirm-label="delete"
        danger
        @confirm="confirmDeleteFile"
        @cancel="deleteTarget = null"
      />
    </template>
  </div>
</template>
