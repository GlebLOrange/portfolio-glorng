<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import AdminDataTable from "@/components/admin/AdminDataTable.vue";
import AdminListFooter from "@/components/admin/AdminListFooter.vue";
import AdminListSkeleton from "@/components/admin/AdminListSkeleton.vue";
import AdminSortableTh from "@/components/admin/AdminSortableTh.vue";
import QrLibraryListItem from "@/components/admin/QrLibraryListItem.vue";
import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import QrGeneratorPanel from "@/components/tools/QrGeneratorPanel.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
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
  <PageShell
    title="qr generator"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'qr generator' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <div class="flex w-full min-w-0 flex-col gap-6 self-stretch">
        <ToolCard align="stretch" size="lg">
          <QrGeneratorPanel ref="panel" @saved="onSaved" />
        </ToolCard>

        <section
          v-if="canReadLibrary"
          class="w-full min-w-0 self-stretch"
          aria-label="saved QR codes"
        >
          <AdminListSkeleton v-if="listLoading && items.length === 0" />
          <EmptyState
            v-else-if="!listLoading && items.length === 0"
            description="no saved QR codes yet. generate one and save it."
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
      </div>
    </ToolLayout>
    <template #footer>
      <AdminListFooter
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
  </PageShell>
</template>
