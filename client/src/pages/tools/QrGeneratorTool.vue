<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import AdminDataTable from "@/components/admin/AdminDataTable.vue";
import AdminSortableTh from "@/components/admin/AdminSortableTh.vue";
import QrLibraryListItem from "@/components/admin/QrLibraryListItem.vue";
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import QrGeneratorPanel from "@/components/tools/QrGeneratorPanel.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ListPaginationFooter from "@/components/ui/ListPaginationFooter.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import { ADMIN_TH_CLASS } from "@/constants/adminDataTable";
import { useClipboard } from "@/composables/useClipboard";
import { useQrLibrary } from "@/composables/useQrLibrary";
import type { QrListItem } from "@/types";

const panel = ref<{
  openSaved: (id: number) => Promise<void>;
  clearEditSession: () => void;
  editingId: number | null;
} | null>(null);

const deletingId = ref<number | null>(null);

const {
  isLocalMode,
  canReadLibrary,
  canWriteLibrary,
  loadOne,
  loadList,
  remove,
  items,
  page,
  total,
  totalPages,
  loading: listLoading,
  deleting,
  hasNextPage,
  hasPreviousPage,
  sort,
  goToPage,
  toggleUpdatedSort,
} = useQrLibrary();

const updatedAriaSort = computed(() => (sort.value === "updated_asc" ? "ascending" : "descending"));
const { copy } = useClipboard();

async function selectSaved(item: QrListItem): Promise<void> {
  await panel.value?.openSaved(item.id);
}

async function copySaved(item: QrListItem): Promise<void> {
  const stored = await loadOne(item.id);
  if (!stored) return;
  await copy(stored.content);
}

async function deleteSaved(id: number): Promise<void> {
  deletingId.value = id;
  const ok = await remove(id);
  deletingId.value = null;
  if (!ok) return;
  if (panel.value?.editingId === id) panel.value.clearEditSession();
  await loadList();
}

async function onSaved(): Promise<void> {
  page.value = 1;
  await loadList();
}

onMounted(() => {
  if (canReadLibrary.value) void loadList();
});
</script>

<template>
  <ToolPageWrapper
    title="qr generator"
    slug="qr-generator"
    description="Generate, customize, and save QR codes for links or text."
    width="lg"
  >
    <QrGeneratorPanel ref="panel" @saved="onSaved" />

    <template #secondary>
      <section
        v-if="canReadLibrary"
        class="flex w-full min-w-0 flex-col gap-3"
        aria-labelledby="saved-qr-heading"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 id="saved-qr-heading" class="m-0 text-sm font-semibold text-surface-sage">
            saved qr codes
          </h2>
          <span
            v-if="isLocalMode"
            class="rounded-md bg-surface-container-high px-2 py-0.5 font-mono text-xs text-on-surface-variant"
          >
            stored in this browser
          </span>
        </div>

        <ListSkeleton
          v-if="listLoading && items.length === 0"
          :rows="3"
          label="Loading saved QR codes"
          row-class="h-14"
        />
        <EmptyState
          v-else-if="!listLoading && items.length === 0"
          description="No saved QR codes yet. Generate one and save it."
        />
        <div v-else class="w-full min-w-0 self-stretch">
          <AdminDataTable table-label="saved QR codes">
            <template #header>
              <th :class="ADMIN_TH_CLASS" scope="col">preview</th>
              <th :class="ADMIN_TH_CLASS" scope="col">label</th>
              <th :class="ADMIN_TH_CLASS" scope="col">content</th>
              <th :class="ADMIN_TH_CLASS" scope="col">level</th>
              <AdminSortableTh
                label="updated"
                :direction="updatedAriaSort"
                @sort="toggleUpdatedSort"
              />
              <th :class="[ADMIN_TH_CLASS, 'w-px text-right']" scope="col">actions</th>
            </template>
            <QrLibraryListItem
              v-for="item in items"
              :key="item.id"
              :item="item"
              :can-write="canWriteLibrary"
              :deleting="deleting && deletingId === item.id"
              @select="selectSaved(item)"
              @copy="copySaved(item)"
              @delete="deleteSaved(item.id)"
            />
          </AdminDataTable>
        </div>
      </section>
    </template>

    <template #footer>
      <ListPaginationFooter
        v-if="canReadLibrary && items.length > 0"
        :total="total"
        :page="page"
        :total-pages="totalPages"
        :has-next-page="hasNextPage"
        :has-previous-page="hasPreviousPage"
        :loading="listLoading"
        item-label="QR codes"
        aria-label="your QR codes pagination"
        @first="goToPage(1)"
        @prev="goToPage(page - 1)"
        @next="goToPage(page + 1)"
        @last="goToPage(totalPages)"
      />
    </template>
  </ToolPageWrapper>
</template>
