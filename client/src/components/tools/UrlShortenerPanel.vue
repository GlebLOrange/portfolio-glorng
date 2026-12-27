<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";

import AdminDataTable from "@/components/admin/AdminDataTable.vue";
import { urlSlugTitle } from "@/utils/urlSlugTitle";
import UrlShortenerListItem from "@/components/admin/UrlShortenerListItem.vue";
import { ADMIN_TH_CLASS } from "@/constants/adminDataTable";
import BaseInput from "@/components/ui/BaseInput.vue";
import ListPaginationFooter from "@/components/ui/ListPaginationFooter.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import { ADMIN_LIST_PAGE_SIZE } from "@/constants/pagination";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useClipboard } from "@/composables/useClipboard";
import { useLocalStorage } from "@/composables/useLocalStorage";
import { usePermissions } from "@/composables/usePermissions";
import type { PaginatedList, UrlItem } from "@/types";
import {
  createGuestShortUrl,
  deleteGuestShortUrl,
  GUEST_URL_SHORTENER_KEY,
  sanitizeGuestShortUrls,
} from "@/utils/guestUrlShortener";
import { ensureHttpsUrl, isShortenablePublicUrl } from "@/utils/safeUrl";
import { publicUrl } from "@/utils/publicLinks";

const urls = ref<UrlItem[]>([]);
const page = ref(1);
const total = ref(0);
const totalPages = ref(0);
const newUrl = ref("");
const formError = ref("");
const deletingId = ref<number | null>(null);
const { copy } = useClipboard();
const { can } = usePermissions();
const canManage = computed(() => can("url-shortener", "read"));
const canWriteServer = computed(() => can("url-shortener", "write"));
/** Local demo store when the account library is unavailable. */
const isLocalMode = computed(() => !canManage.value);
const canWrite = computed(() => isLocalMode.value || canWriteServer.value);
const { loading: listLoading, run: runList } = useApiAction();
const { loading, lastError, run: runCreate } = useApiAction();
const { run: runDelete } = useApiAction();

const guestStored = useLocalStorage<unknown>(GUEST_URL_SHORTENER_KEY, []);
const guestUrls = ref<UrlItem[]>(sanitizeGuestShortUrls(guestStored.value));

watch(
  guestUrls,
  (next) => {
    guestStored.value = next;
  },
  { deep: true },
);

watch(isLocalMode, (local) => {
  if (local) {
    guestUrls.value = sanitizeGuestShortUrls(guestStored.value);
    page.value = 1;
    syncLocalPage();
  } else {
    void loadUrls();
  }
});

const hasNextPage = computed(() => page.value < totalPages.value);
const hasPreviousPage = computed(() => page.value > 1);
const canShorten = computed(() => Boolean(newUrl.value.trim()) && !loading.value);

const URL_FORMAT_HINT = "enter a public https URL like https://example.com";

const urlTone = computed<"error" | undefined>(() => {
  if (!formError.value && !newUrl.value.trim()) return undefined;
  if (formError.value) return "error";
  if (newUrl.value.trim() && !isShortenablePublicUrl(newUrl.value)) return "error";
  return undefined;
});

const urlError = computed(() => {
  if (formError.value) return formError.value;
  if (newUrl.value.trim() && !isShortenablePublicUrl(newUrl.value)) return URL_FORMAT_HINT;
  return undefined;
});

function syncLocalPage(): void {
  const all = guestUrls.value;
  total.value = all.length;
  totalPages.value = Math.max(1, Math.ceil(all.length / ADMIN_LIST_PAGE_SIZE) || 1);
  if (all.length === 0) {
    totalPages.value = 0;
    urls.value = [];
    return;
  }
  if (page.value > totalPages.value) {
    page.value = totalPages.value;
  }
  const start = (page.value - 1) * ADMIN_LIST_PAGE_SIZE;
  urls.value = all.slice(start, start + ADMIN_LIST_PAGE_SIZE);
}

async function loadUrls(): Promise<void> {
  if (isLocalMode.value) {
    syncLocalPage();
    return;
  }
  if (!canManage.value) return;
  const data = await runList(
    () =>
      api.get<PaginatedList<UrlItem>>("/tools/url-shortener", {
        params: { page: page.value, per_page: ADMIN_LIST_PAGE_SIZE },
      }),
    {
      errorFallback: "Failed to load URLs",
    },
  );
  if (data) {
    urls.value = data.data.items;
    total.value = data.data.total;
    totalPages.value = data.data.pages;
  }
}

function goToPage(nextPage: number): void {
  if (nextPage < 1) return;
  if (totalPages.value > 0 && nextPage > totalPages.value) return;
  page.value = nextPage;
  void loadUrls();
}

async function createUrl(): Promise<void> {
  const trimmed = newUrl.value.trim();
  if (!trimmed) return;
  formError.value = "";
  if (!isShortenablePublicUrl(trimmed)) {
    formError.value = URL_FORMAT_HINT;
    return;
  }

  if (isLocalMode.value) {
    const result = createGuestShortUrl(guestUrls.value, trimmed, urlSlugTitle(trimmed), null);
    if (!result.ok) {
      formError.value = result.error;
      return;
    }
    guestUrls.value = result.next;
    newUrl.value = "";
    formError.value = "";
    page.value = 1;
    syncLocalPage();
    return;
  }

  const result = await runCreate(
    () =>
      api.post("/tools/url-shortener", {
        original_url: ensureHttpsUrl(trimmed),
        title: urlSlugTitle(trimmed),
      }),
    { successMessage: "URL created", errorFallback: "Failed to create URL" },
  );
  if (result) {
    newUrl.value = "";
    formError.value = "";
    if (canManage.value) {
      page.value = 1;
      await loadUrls();
    }
    return;
  }
  // Keep a durable inline error — toast alone is easy to miss after submit.
  formError.value = lastError.value ?? "Failed to create URL";
}

async function deleteUrl(id: number): Promise<void> {
  if (isLocalMode.value) {
    deletingId.value = id;
    guestUrls.value = deleteGuestShortUrl(guestUrls.value, id);
    deletingId.value = null;
    syncLocalPage();
    return;
  }
  deletingId.value = id;
  const result = await runDelete(() => api.delete(`/tools/url-shortener/${id}`), {
    successMessage: "URL deleted",
    errorFallback: "Failed to delete URL",
  });
  deletingId.value = null;
  if (result) {
    await loadUrls();
  }
}

function onCopy(url: UrlItem): void {
  if (isLocalMode.value) {
    void copy(url.original_url, "Copied original URL");
    return;
  }
  void copy(publicUrl("s", url.code), "Copied short link");
}

onMounted(() => {
  if (isLocalMode.value) {
    guestUrls.value = sanitizeGuestShortUrls(guestStored.value);
  }
  void loadUrls();
});
</script>

<template>
  <div
    v-if="isLocalMode"
    role="note"
    class="flex w-full min-w-0 flex-wrap items-center justify-between gap-2 rounded-lg border border-surface-border bg-surface-card/60 px-3 py-2 text-xs text-surface-mid"
  >
    <span class="min-w-0">
      Local preview — codes stay in this browser and do not redirect via
      <code class="font-data text-surface-light">/s/</code>. Sign in for live short links.
    </span>
    <span
      class="shrink-0 rounded-md bg-surface-dark/60 px-2 py-0.5 font-data text-[11px] text-surface-muted"
    >
      saved in this browser
    </span>
  </div>

  <div class="page-tool-actions">
    <form
      class="mx-auto flex w-full min-w-0 flex-col gap-2 sm:flex-row sm:items-start sm:justify-center"
      @submit.prevent="createUrl"
    >
      <BaseInput
        v-model="newUrl"
        type="url"
        inputmode="url"
        autocomplete="url"
        autocapitalize="none"
        autocorrect="off"
        spellcheck="false"
        class="w-full min-w-0 sm:w-80"
        compact
        label="url"
        tip="https://example.com"
        :tone="urlTone"
        :error="urlError"
        @update:model-value="formError = ''"
      />
      <ToolbarPillButton
        action="create"
        type="submit"
        class="w-full shrink-0 sm:w-auto"
        :disabled="!canShorten"
      >
        {{ loading ? "creating…" : "shorten" }}
      </ToolbarPillButton>
    </form>
  </div>

  <div class="w-full min-w-0 self-stretch">
    <ListSkeleton
      v-if="listLoading && !isLocalMode"
      :rows="4"
      label="loading shortened URLs"
      row-class="h-14"
    />

    <template v-else>
      <div v-if="urls.length > 0" class="min-w-0">
        <AdminDataTable table-label="shortened URLs">
          <template #header>
            <th :class="ADMIN_TH_CLASS" scope="col">
              {{ isLocalMode ? "preview link" : "short link" }}
            </th>
            <th :class="[ADMIN_TH_CLASS, 'w-px text-right']" scope="col">actions</th>
          </template>
          <UrlShortenerListItem
            v-for="url in urls"
            :key="url.id"
            v-memo="[url, canWrite, isLocalMode, deletingId === url.id]"
            :url="url"
            :can-write="canWrite"
            :local-row="isLocalMode"
            :deleting="deletingId === url.id"
            @copy="onCopy(url)"
            @delete="deleteUrl(url.id)"
          />
        </AdminDataTable>
      </div>

      <EmptyState v-else>no shortened URLs yet. create one above.</EmptyState>
    </template>
  </div>
  <ListPaginationFooter
    v-if="!(listLoading && !isLocalMode) && urls.length > 0"
    :total="total"
    :page="page"
    :total-pages="totalPages"
    :has-next-page="hasNextPage"
    :has-previous-page="hasPreviousPage"
    :loading="listLoading"
    item-label="URLs"
    aria-label="short URLs pagination"
    @first="goToPage(1)"
    @prev="goToPage(page - 1)"
    @next="goToPage(page + 1)"
    @last="goToPage(totalPages)"
  />
</template>
