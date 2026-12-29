<script setup lang="ts">
import { computed, defineAsyncComponent, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import SiteLogo from "@/components/brand/SiteLogo.vue";
import { useCachedApi } from "@/composables/useCachedApi";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import { useAuthStore } from "@/stores/auth";
import type { DonationsConfig } from "@/types";
import { consumeQueryParams } from "@/utils/consumeQueryParams";
import { isConstrainedSurface, isManagedSurface } from "@/utils/publicSurface";

const DonationsBlock = defineAsyncComponent(
  () => import("@/components/donations/DonationsBlock.vue"),
);

const auth = useAuthStore();
const portfolioTools = usePortfolioTools();
const route = useRoute();
const router = useRouter();
const showDonationThanks = ref(false);
const showLoginLink = computed(
  () =>
    !auth.isAuthenticated &&
    (!isConstrainedSurface || (isManagedSurface && portfolioTools.hasAuthGatedTools.value)),
);

/** Only show support strip on public utility/content pages opting in via route meta (disabled on constrained surfaces). */
const showDonations = computed(() => !isConstrainedSurface && route.meta.showDonations === true);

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
    donationsFetched.value = true;
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
    donationsError.value = true;
  }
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

watch(
  () => route.query.donated,
  (donated) => {
    if (String(donated ?? "") === "1") {
      showDonationThanks.value = true;
      void consumeQueryParams(router, route.path, route.query, ["donated"]);
    }
  },
  { immediate: true },
);
</script>

<template>
  <footer
    class="border-t border-outline-variant py-10 pb-[calc(2.5rem+env(safe-area-inset-bottom))]"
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

    <nav
      aria-label="footer"
      class="flex flex-wrap items-center justify-center gap-x-4 gap-y-2 print:hidden"
    >
      <router-link to="/privacy" class="nav-link-quiet inline-flex min-h-11 items-center px-1">
        privacy policy
      </router-link>
      <router-link
        v-if="showLoginLink"
        to="/login"
        class="nav-link-quiet inline-flex min-h-11 items-center px-1"
      >
        login
      </router-link>
    </nav>

    <div class="site-header-shell mx-auto mt-4 flex w-full items-center justify-center px-6">
      <div class="flex flex-wrap items-center justify-center gap-3">
        <SiteLogo class-name="h-7 w-7" />
        <p class="flex flex-wrap items-center justify-center text-sm">
          <span class="font-semibold text-surface-light">Gleb.Y</span>
        </p>
      </div>
    </div>
  </footer>
</template>
