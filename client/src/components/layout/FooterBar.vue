<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import SiteLogo from "@/components/brand/SiteLogo.vue";
import CopyIcon from "@/components/icons/CopyIcon.vue";
import { useCachedApi } from "@/composables/useCachedApi";
import { useClipboard } from "@/composables/useClipboard";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { useAuthStore } from "@/stores/auth";
import type { DonationsConfig } from "@/types";
import { consumeQueryParams } from "@/utils/consumeQueryParams";
import { isResumeSurface } from "@/utils/publicSurface";
import { safeNavigationHref } from "@/utils/safeUrl";

const DonationsBlock = defineAsyncComponent(
  () => import("@/components/donations/DonationsBlock.vue"),
);

const year = new Date().getFullYear();
const auth = useAuthStore();
const route = useRoute();
const router = useRouter();
const showDonationThanks = ref(false);
const { copy } = useClipboard();

const contactEmail = RESUME_FALLBACK.links.email?.trim() ?? "";
const locationLabel = RESUME_FALLBACK.location?.trim() ?? "";
const githubHref = safeNavigationHref(RESUME_FALLBACK.links.github ?? "");
const linkedinHref = safeNavigationHref(RESUME_FALLBACK.links.linkedin ?? "");

/** Only show support strip on public utility/content pages opting in via route meta. */
const showDonations = computed(() => route.meta.showDonations === true);

const {
  data: donations,
  loading: donationsLoading,
  fetch: fetchDonations,
} = useCachedApi<DonationsConfig>("/donations/config");
const donationsError = ref(false);
const donationsFetched = ref(false);

async function loadDonations(): Promise<void> {
  donationsError.value = false;
  try {
    await fetchDonations();
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
    donationsError.value = true;
  } finally {
    donationsFetched.value = true;
  }
}

async function copyEmail(): Promise<void> {
  if (!contactEmail) return;
  await copy(contactEmail);
}

watch(
  showDonations,
  (visible) => {
    if (visible && !donationsFetched.value) {
      void loadDonations();
    }
  },
  { immediate: true },
);

onMounted(() => {
  if (String(route.query.donated ?? "") === "1") {
    showDonationThanks.value = true;
    void consumeQueryParams(router, route.path, route.query, ["donated"]);
  }
});

onUnmounted(() => {
  showDonationThanks.value = false;
});
</script>

<template>
  <footer
    class="border-t border-surface-border py-10 pb-[calc(2.5rem+env(safe-area-inset-bottom))]"
  >
    <div
      v-if="showDonations"
      class="mx-auto mb-4 flex max-w-lg flex-wrap items-center justify-center gap-x-3 gap-y-2 print:hidden"
    >
      <p class="text-meta">support this work</p>
      <p v-if="showDonationThanks" class="text-label text-status-success" role="status">
        thanks for your support
      </p>
      <div
        v-if="donationsLoading && !donationsFetched"
        class="h-8 w-24 animate-pulse rounded-lg bg-surface-card"
        aria-busy="true"
      />
      <DonationsBlock v-else-if="donations" layout="center" :config="donations" />
      <p v-else-if="donationsError" class="text-label text-status-error" role="status">
        support options unavailable
      </p>
    </div>

    <div
      class="site-header-shell mx-auto flex w-full flex-col items-center justify-between gap-6 px-6 sm:flex-row"
    >
      <div class="flex items-center gap-3">
        <SiteLogo class-name="h-7 w-7" />
        <p class="text-sm">
          <span class="font-semibold text-surface-light">Gleb.Y</span>
          <span v-if="locationLabel" class="mx-1.5 text-surface-muted">·</span>
          <span v-if="locationLabel" class="text-surface-muted">{{ locationLabel }}</span>
        </p>
      </div>

      <div class="flex flex-wrap items-center justify-center gap-4 text-sm">
        <a
          v-if="githubHref"
          :href="githubHref"
          target="_blank"
          rel="noopener noreferrer"
          class="nav-link-quiet inline-flex min-h-11 items-center px-1"
        >
          GitHub
          <span class="sr-only">(opens in new tab)</span>
        </a>
        <a
          v-if="linkedinHref"
          :href="linkedinHref"
          target="_blank"
          rel="noopener noreferrer"
          class="nav-link-quiet inline-flex min-h-11 items-center px-1"
        >
          LinkedIn
          <span class="sr-only">(opens in new tab)</span>
        </a>
        <button
          v-if="contactEmail"
          type="button"
          class="inline-flex min-h-11 items-center gap-1.5 rounded-lg border border-surface-border bg-page px-3.5 text-xs font-medium text-surface-light transition-colors hover:bg-surface-card focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
          @click="copyEmail"
        >
          <CopyIcon class-name="size-3.5 shrink-0 text-surface-muted" />
          Copy email
        </button>
      </div>
    </div>

    <nav
      aria-label="footer"
      class="mt-6 flex flex-wrap items-center justify-center gap-x-4 gap-y-2 print:hidden"
    >
      <router-link
        v-if="!isResumeSurface"
        to="/news"
        class="nav-link-quiet inline-flex min-h-11 items-center px-1"
      >
        News
      </router-link>
      <router-link
        v-if="!isResumeSurface"
        to="/tools"
        class="nav-link-quiet inline-flex min-h-11 items-center px-1"
      >
        Tools
      </router-link>
      <router-link to="/privacy" class="nav-link-quiet inline-flex min-h-11 items-center px-1">
        Privacy policy
      </router-link>
      <router-link
        v-if="!isResumeSurface && !auth.isAuthenticated"
        to="/login"
        class="nav-link-quiet inline-flex min-h-11 items-center px-1"
      >
        Login
      </router-link>
    </nav>
    <p class="mt-4 text-center text-sm text-surface-muted">&copy; {{ year }} Gleb.Y</p>
  </footer>
</template>
