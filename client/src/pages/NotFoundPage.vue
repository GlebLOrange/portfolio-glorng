<script setup lang="ts">
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

import StatusBadge from "@/components/ui/StatusBadge.vue";
import { httpStatusClass } from "@/constants/httpStatusColors";
import {
  NOT_FOUND_DEFAULT,
  NOT_FOUND_RECOVERY,
  notFoundContextForSegment,
  type NotFoundPathContext,
} from "@/constants/notFoundPage";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import { isConstrainedSurface } from "@/utils/publicSurface";

const route = useRoute();
const router = useRouter();
const portfolioTools = usePortfolioTools();

/** Warm copy for intentional public-surface gaps (pricing / terms / signup). */
function contextForPath(fullPath: string): NotFoundPathContext | null {
  const first = fullPath.toLowerCase().split(/[/?#]/).find(Boolean) ?? "";
  return notFoundContextForSegment(first);
}

const context = computed(() => contextForPath(route.fullPath));
const heading = computed(() => context.value?.title ?? NOT_FOUND_DEFAULT.heading);

/** First path segment as a recovery target, e.g. /privacy/asd → /privacy. */
const parentPath = computed((): string | null => {
  const segments = route.path.split("/").filter(Boolean);
  if (segments.length < 2) return null;
  return `/${segments[0]}`;
});

const pathStartsWithPrivacy = computed(() => route.path.toLowerCase().startsWith("/privacy"));

const showPrivacyLink = computed(
  () => isConstrainedSurface || Boolean(context.value?.showPrivacy) || pathStartsWithPrivacy.value,
);
const showToolsRecovery = computed(
  () => !isConstrainedSurface || portfolioTools.hasEnabledTools.value,
);
const showNewsRecovery = computed(
  () => !isConstrainedSurface || portfolioTools.isToolEnabled("news"),
);

/** Parent recovery when it isn't already covered by privacy / tools / news links. */
const parentRecovery = computed((): { to: string; label: string } | null => {
  const parent = parentPath.value;
  if (!parent) return null;
  const label = parent.slice(1).toLowerCase();
  if (label === "privacy" || label === "tools" || label === "news") return null;
  return { to: parent, label };
});

function goBack(): void {
  if (typeof window !== "undefined" && window.history.length > 1) {
    router.back();
    return;
  }
  if (parentPath.value) {
    void router.push(parentPath.value);
    return;
  }
  void router.push("/");
}
</script>

<template>
  <div class="flex min-h-[calc(100dvh-10rem)] items-center justify-center px-6 py-10 md:py-12">
    <div class="flex w-full max-w-md flex-col items-center gap-4 text-center">
      <StatusBadge label="404" :class-name="httpStatusClass(404)" size="md" />
      <h1 class="text-2xl font-bold leading-none text-surface-light">{{ heading }}</h1>
      <p v-if="context" class="text-sm text-surface-mid">{{ context.body }}</p>
      <p v-else class="text-sm text-surface-mid">
        {{ NOT_FOUND_DEFAULT.body }}
      </p>
      <p class="max-w-full text-meta font-data break-all text-surface-muted">
        {{ route.fullPath }}
      </p>

      <div class="mt-2 flex flex-wrap items-center justify-center gap-3">
        <RouterLink to="/" class="cta-primary">{{ NOT_FOUND_RECOVERY.home }}</RouterLink>
        <button type="button" class="cta-secondary" @click="goBack">
          {{ NOT_FOUND_RECOVERY.goBack }}
        </button>
      </div>

      <nav
        aria-label="recovery links"
        class="mt-1 flex flex-wrap items-center justify-center gap-x-6 gap-y-2"
      >
        <RouterLink
          v-if="showPrivacyLink"
          to="/privacy"
          class="nav-link inline-flex min-h-11 items-center px-0.5 text-sm underline-offset-4 hover:underline"
        >
          {{ NOT_FOUND_RECOVERY.privacy }}
        </RouterLink>
        <RouterLink
          v-if="parentRecovery"
          :to="parentRecovery.to"
          class="nav-link inline-flex min-h-11 items-center px-0.5 text-sm underline-offset-4 hover:underline"
        >
          {{ parentRecovery.label }}
        </RouterLink>
        <RouterLink
          v-if="!isConstrainedSurface"
          to="/#experience"
          class="nav-link inline-flex min-h-11 items-center px-0.5 text-sm underline-offset-4 hover:underline"
        >
          {{ NOT_FOUND_RECOVERY.experience }}
        </RouterLink>
        <RouterLink
          v-if="showToolsRecovery"
          to="/tools"
          class="nav-link inline-flex min-h-11 items-center px-0.5 text-sm underline-offset-4 hover:underline"
        >
          {{ NOT_FOUND_RECOVERY.tools }}
        </RouterLink>
        <RouterLink
          v-if="showNewsRecovery"
          to="/news"
          class="nav-link inline-flex min-h-11 items-center px-0.5 text-sm underline-offset-4 hover:underline"
        >
          {{ NOT_FOUND_RECOVERY.news }}
        </RouterLink>
      </nav>
    </div>
  </div>
</template>
