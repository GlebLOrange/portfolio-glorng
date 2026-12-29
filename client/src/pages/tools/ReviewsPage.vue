<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import CheckIcon from "@/components/icons/CheckIcon.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import StarIcon from "@/components/icons/StarIcon.vue";
import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseTextarea from "@/components/ui/BaseTextarea.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import ListSkeleton from "@/components/ui/ListSkeleton.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { EMAIL_FORMAT_HINT, isValidEmail } from "@/constants/contactMeta";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import { formatDate } from "@/utils/format";

const NAME_MAX = 120;
const THEME_MAX = 255;
const MESSAGE_MAX = 5000;

const TOPIC_PRESETS = [
  "Portfolio & CV",
  "Developer Utilities",
  "UI & Performance",
  "Work Inquiry",
] as const;

interface PublicReviewItem {
  id: number;
  author_name: string;
  theme: string;
  message: string;
  rating: number | null;
  created_at: string;
}

interface PublicReviewListResponse {
  items: PublicReviewItem[];
  total: number;
  average_rating: number | null;
  preloaded: boolean;
}

const reviews = ref<PublicReviewItem[]>([]);
const total = ref(0);
const averageRating = ref<number | null>(null);
const isPreloaded = ref(false);
const loadFailed = ref(false);

const authorName = ref("");
const email = ref("");
const theme = ref("");
const message = ref("");
const rating = ref<number>(5);
const submittedBanner = ref(false);

const { loading: loadingReviews, run: runLoad } = useApiAction();
const { loading: submitting, run: runSubmit } = useApiAction();

const emailTone = computed<"error" | "success" | undefined>(() => {
  if (!email.value.trim()) return undefined;
  return isValidEmail(email.value) ? "success" : "error";
});

const emailError = computed(() => (emailTone.value === "error" ? EMAIL_FORMAT_HINT : undefined));

const canSubmit = computed(
  () =>
    isValidEmail(email.value) &&
    theme.value.trim().length > 0 &&
    message.value.trim().length > 0 &&
    rating.value >= 1 &&
    rating.value <= 5,
);

const messageHint = computed(() => `${message.value.length}/${MESSAGE_MAX}`);

const reviewCountLabel = computed(() =>
  total.value === 1 ? "1 review" : `${total.value} reviews`,
);

async function loadReviews(): Promise<void> {
  loadFailed.value = false;
  const data = await runLoad(
    async () => {
      const response = await api.get<PublicReviewListResponse>("/feedback/public");
      return response.data;
    },
    { errorMessage: "Failed to load reviews", logErrors: false },
  );
  if (!data) {
    loadFailed.value = true;
    return;
  }
  reviews.value = data.items;
  total.value = data.total;
  averageRating.value = data.average_rating;
  isPreloaded.value = data.preloaded;
}

function selectTopic(preset: string): void {
  theme.value = preset;
}

function setRating(stars: number): void {
  rating.value = stars;
}

function resetForm(): void {
  authorName.value = "";
  email.value = "";
  theme.value = "";
  message.value = "";
  rating.value = 5;
}

async function submitReview(): Promise<void> {
  if (submitting.value || !canSubmit.value) return;
  submittedBanner.value = false;
  const ok = await runSubmit(
    async () => {
      await api.post("/feedback", {
        author_name: authorName.value.trim(),
        email: email.value.trim(),
        theme: theme.value.trim(),
        message: message.value.trim(),
        rating: rating.value,
      });
      return true;
    },
    {
      successMessage: "Review sent — thank you!",
      errorMessage: "Failed to send review",
    },
  );
  if (!ok) return;
  resetForm();
  submittedBanner.value = true;
}

onMounted(() => {
  void loadReviews();
});
</script>

<template>
  <ToolPageWrapper
    title="reviews & feedback"
    slug="reviews"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'reviews' }]"
    back-to="/tools"
    width="full"
    :framed="false"
    description="Curated notes from visitors and peers — plus a direct form that notifies Gleb."
  >
    <div
      class="mb-6 flex flex-wrap items-center gap-x-6 gap-y-2 rounded-xl bg-surface-card px-5 py-3.5"
    >
      <div class="flex items-baseline gap-2">
        <span class="font-data text-2xl font-semibold text-surface-light">
          {{ averageRating !== null ? averageRating.toFixed(1) : "—" }}
        </span>
        <span class="text-xs text-surface-muted">/ 5.0</span>
      </div>
      <div class="flex items-center gap-2 text-sm text-surface-sage">
        <span class="font-medium text-surface-light">{{ reviewCountLabel }}</span>
        <span aria-hidden="true" class="text-surface-muted">·</span>
        <span class="text-xs text-surface-muted">
          {{ isPreloaded ? "curated showcase" : "moderated visitor reviews" }}
        </span>
      </div>
    </div>

    <div class="grid grid-cols-1 gap-6 lg:grid-cols-12 lg:items-start">
      <section aria-labelledby="reviews-list-heading" class="min-w-0 space-y-4 lg:col-span-7">
        <h2 id="reviews-list-heading" class="text-sm font-semibold text-surface-light">
          recent notes
        </h2>

        <ListSkeleton
          v-if="loadingReviews && reviews.length === 0"
          :rows="3"
          label="Loading reviews"
          row-class="h-32"
          gap-class="space-y-4"
        />

        <ErrorState
          v-else-if="loadFailed && reviews.length === 0"
          message="Could not load reviews right now."
          show-retry
          retry-label="Retry"
          @retry="loadReviews"
        />

        <EmptyState
          v-else-if="reviews.length === 0"
          description="no published reviews yet — be the first to leave a note."
        />

        <div v-else class="grid grid-cols-1 gap-4">
          <article
            v-for="item in reviews"
            :key="item.id"
            class="flex min-w-0 flex-col gap-3 rounded-xl bg-surface-card p-5"
          >
            <header class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex min-w-0 flex-wrap items-center gap-2">
                <h3 class="m-0 text-sm font-semibold text-surface-light">
                  {{ item.author_name }}
                </h3>
                <span
                  class="rounded-md bg-surface-grid px-2 py-0.5 font-data text-xs text-surface-muted"
                >
                  {{ item.theme }}
                </span>
              </div>
              <div
                v-if="item.rating !== null"
                class="flex items-center gap-0.5 text-accent-coral"
                :aria-label="`${item.rating} out of 5 stars`"
              >
                <StarIcon
                  v-for="n in 5"
                  :key="n"
                  class-name="size-4"
                  :filled="n <= item.rating"
                  :class="n <= item.rating ? 'text-accent-coral' : 'text-surface-border'"
                />
              </div>
            </header>

            <p
              class="m-0 whitespace-pre-wrap break-words text-sm leading-relaxed text-surface-sage"
            >
              {{ item.message }}
            </p>

            <footer class="text-xs text-surface-muted">
              <time :datetime="item.created_at">{{ formatDate(item.created_at) }}</time>
            </footer>
          </article>
        </div>
      </section>

      <section
        aria-labelledby="leave-review-heading"
        class="min-w-0 rounded-xl bg-surface-card p-5 lg:sticky lg:top-24 lg:col-span-5"
      >
        <h2 id="leave-review-heading" class="mb-1 text-base font-semibold text-surface-light">
          leave a review
        </h2>
        <p class="mb-4 text-xs leading-relaxed text-surface-muted">
          Share feedback on the portfolio or tools. Gleb receives an email notification and reviews
          appear publicly once approved.
        </p>

        <div
          v-if="submittedBanner"
          role="status"
          aria-live="polite"
          class="mb-4 flex items-start gap-2.5 rounded-lg bg-surface-grid px-3.5 py-3 text-xs leading-relaxed text-surface-light"
        >
          <CheckIcon class-name="mt-0.5 size-4 shrink-0 text-status-success" />
          <p class="m-0">
            Thank you — your review was sent and Gleb has been notified. It will appear here after
            moderation.
          </p>
        </div>

        <form class="flex flex-col gap-3.5" @submit.prevent="submitReview">
          <fieldset class="m-0 border-0 p-0">
            <legend class="mb-1.5 text-xs font-medium text-surface-mid">rating</legend>
            <div
              role="radiogroup"
              aria-label="Rating out of 5 stars"
              class="flex items-center gap-1"
            >
              <button
                v-for="star in 5"
                :key="star"
                type="button"
                role="radio"
                :aria-checked="rating === star"
                :aria-label="`${star} ${star === 1 ? 'star' : 'stars'}`"
                class="grid size-11 place-items-center rounded-lg border border-transparent transition-colors outline-none hover:border-accent-coral focus-visible:ring-2"
                :class="[
                  FOCUS_RING_DEFAULT,
                  star <= rating ? 'text-accent-coral' : 'text-surface-muted',
                ]"
                @click="setRating(star)"
              >
                <StarIcon class-name="size-5" :filled="star <= rating" />
              </button>
              <span class="ml-1 font-data text-xs text-surface-muted">{{ rating }}/5</span>
            </div>
          </fieldset>

          <div class="space-y-1.5">
            <span class="block text-xs font-medium text-surface-mid">quick topic</span>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="preset in TOPIC_PRESETS"
                :key="preset"
                type="button"
                class="inline-flex min-h-9 items-center rounded-lg border px-2.5 text-xs font-medium transition-colors outline-none focus-visible:ring-2"
                :class="[
                  FOCUS_RING_DEFAULT,
                  theme === preset
                    ? 'border-accent-coral bg-accent-coral/10 text-surface-light'
                    : 'border-transparent bg-surface-grid text-surface-sage hover:border-accent-coral hover:text-surface-light',
                ]"
                @click="selectTopic(preset)"
              >
                {{ preset }}
              </button>
            </div>
          </div>

          <BaseInput
            id="review-name"
            v-model="authorName"
            label="name (optional)"
            placeholder="Elena K."
            autocomplete="name"
            :maxlength="NAME_MAX"
          />

          <div class="space-y-1">
            <BaseInput
              id="review-email"
              v-model="email"
              type="email"
              label="email"
              placeholder="you@example.com"
              autocomplete="email"
              :tone="emailTone"
              :error="emailError"
            />
            <p class="text-xs text-surface-muted">
              Private — never published, only used if Gleb replies.
            </p>
          </div>

          <BaseInput
            id="review-theme"
            v-model="theme"
            label="topic"
            placeholder="Portfolio, tools, or collaboration"
            :maxlength="THEME_MAX"
          />

          <div class="space-y-1">
            <BaseTextarea
              id="review-message"
              v-model="message"
              label="review"
              placeholder="What worked well or what could be improved?"
              :rows="4"
              :maxlength="MESSAGE_MAX"
            />
            <p class="text-xs text-surface-muted" aria-live="polite">{{ messageHint }}</p>
          </div>

          <div class="pt-1">
            <BaseButton
              variant="primary"
              type="submit"
              :icon="false"
              class="w-full justify-center"
              :disabled="submitting || !canSubmit"
            >
              <PaperPlaneIcon class-name="size-4 shrink-0" />
              {{ submitting ? "sending…" : "submit review" }}
            </BaseButton>
          </div>
        </form>
      </section>
    </div>
  </ToolPageWrapper>
</template>
