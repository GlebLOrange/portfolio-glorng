<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import ListPaginationFooter from "@/components/ui/ListPaginationFooter.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import { Card } from "@/components/ui/card";
import { formatNewsDate, newsArticleDisplayDate, useNews } from "@/composables/useNews";
import { useScrollListFingerprint } from "@/composables/useScrollListFingerprint";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import type { NewsArticle } from "@/types";

const router = useRouter();

const {
  articles,
  page,
  total,
  totalPages,
  listLoading,
  listError,
  hasNextPage,
  loadNews,
  loadNewsTags,
  goToPage,
} = useNews();

const tags = ref<string[]>([]);
const selectedTag = ref("");

useScrollListFingerprint(
  () => `${selectedTag.value}:${page.value}:${total.value}:${articles.value[0]?.id ?? ""}`,
);

const emptyDescription = computed(() =>
  selectedTag.value
    ? `No articles match #${selectedTag.value}.`
    : "No articles published yet. Check back shortly.",
);

function articleHref(slug: string): string {
  return router.resolve({ name: "news-article", params: { slug } }).href;
}

function cardTitle(item: NewsArticle): string {
  return item.original_title?.trim() || item.title;
}

/** SPA navigate on primary click; keep modifier/middle-click as native href. */
function onArticleClick(event: MouseEvent, slug: string): void {
  if (event.defaultPrevented || event.button !== 0) return;
  if (event.metaKey || event.altKey || event.ctrlKey || event.shiftKey) return;
  event.preventDefault();
  void router.push({ name: "news-article", params: { slug } });
}

async function loadCurrentNews(): Promise<void> {
  await loadNews(selectedTag.value ? { tag: selectedTag.value } : {});
}

function selectTag(nextTag: string): void {
  const normalized = selectedTag.value === nextTag ? "" : nextTag;
  selectedTag.value = normalized;
  if (page.value !== 1) {
    page.value = 1;
    return;
  }
  void loadCurrentNews();
}

function clearTagFilter(): void {
  if (!selectedTag.value) return;
  selectedTag.value = "";
  if (page.value !== 1) {
    page.value = 1;
    return;
  }
  void loadCurrentNews();
}

onMounted(async () => {
  if (typeof loadNewsTags === "function") {
    void loadNewsTags().then((loaded) => {
      tags.value = loaded;
    });
  }
  await loadCurrentNews();
});

watch(page, () => {
  void loadCurrentNews();
});
</script>

<template>
  <PageShell
    title="news digest"
    :breadcrumbs="[{ label: 'news', to: '/news' }]"
    back-to="/"
    body-width="full"
    surface="editorial"
    visible-heading
    description="Curated worldwide tech and industry headlines ingested automatically on a scheduled pipeline."
  >
    <div
      v-if="tags.length > 0"
      class="mb-6 flex flex-wrap items-center gap-1.5"
      role="group"
      aria-label="filter news by tag"
    >
      <button
        type="button"
        :aria-pressed="selectedTag === ''"
        :class="[
          'inline-flex h-9 shrink-0 items-center rounded-lg border px-2.5 font-data text-xs font-medium transition-colors',
          'focus-visible:outline-none focus-visible:ring-2',
          FOCUS_RING_DEFAULT,
          selectedTag === ''
            ? 'border-outline bg-primary-container text-on-primary-container'
            : 'border-outline-variant bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface',
        ]"
        @click="clearTagFilter"
      >
        all
      </button>
      <button
        v-for="tag in tags"
        :key="tag"
        type="button"
        :aria-pressed="selectedTag === tag"
        :class="[
          'inline-flex h-9 shrink-0 items-center rounded-lg border px-2.5 font-data text-xs font-medium transition-colors',
          'focus-visible:outline-none focus-visible:ring-2',
          FOCUS_RING_DEFAULT,
          selectedTag === tag
            ? 'border-outline bg-primary-container text-on-primary-container'
            : 'border-outline-variant bg-surface-container-low text-on-surface-variant hover:bg-surface-container-high hover:text-on-surface',
        ]"
        @click="selectTag(tag)"
      >
        #{{ tag }}
      </button>
    </div>

    <ListSkeleton
      v-if="listLoading"
      :rows="5"
      label="Loading news"
      row-class="h-40"
      gap-class="space-y-4"
    />

    <ErrorState v-else-if="listError" :message="listError" show-retry @retry="loadCurrentNews" />

    <section v-else-if="articles.length" class="min-w-0 space-y-4">
      <Card
        v-for="item in articles"
        :key="item.id"
        v-memo="[item]"
        as="a"
        :href="articleHref(item.slug)"
        variant="compact"
        hoverable
        class="min-w-0 block"
        :aria-labelledby="`news-card-title-${item.id}`"
        @click="onArticleClick($event, item.slug)"
      >
        <div
          class="mb-2 flex min-w-0 items-center justify-between gap-2 text-xs text-surface-muted"
        >
          <div class="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
            <span class="shrink-0 text-xs text-accent-coral">
              {{ item.source_name }}
            </span>
            <time
              class="text-datetime shrink-0 whitespace-nowrap lowercase"
              :datetime="newsArticleDisplayDate(item)"
            >
              {{ formatNewsDate(newsArticleDisplayDate(item)) }}
            </time>
          </div>
          <div v-if="item.tags.length" class="flex flex-wrap items-center justify-end gap-2">
            <span v-for="tag in item.tags" :key="tag" class="news-tag-chip"> #{{ tag }} </span>
          </div>
        </div>

        <h2 :id="`news-card-title-${item.id}`" class="card-title mb-2 min-w-0 text-balance">
          {{ cardTitle(item) }}
        </h2>

        <p class="break-words text-sm text-surface-mid">{{ item.summary }}</p>
      </Card>
    </section>

    <EmptyState v-else title="no news yet" :description="emptyDescription">
      <template v-if="selectedTag" #action>
        <BaseButton variant="ghost" size="sm" :icon="false" class="gap-1.5" @click="clearTagFilter">
          <CloseIcon class-name="size-4 shrink-0" />
          clear filter
        </BaseButton>
      </template>
    </EmptyState>

    <template #footer>
      <ListPaginationFooter
        v-if="!listLoading && !listError && articles.length > 0"
        :total="total"
        :page="page"
        :total-pages="totalPages"
        :has-next-page="hasNextPage"
        :has-previous-page="page > 1"
        :loading="listLoading"
        item-label="articles"
        aria-label="news pagination"
        always-show-controls
        @first="goToPage(1)"
        @prev="goToPage(page - 1)"
        @next="goToPage(page + 1)"
        @last="goToPage(totalPages)"
      />
    </template>
  </PageShell>
</template>
