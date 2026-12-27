<script setup lang="ts">
import { computed } from "vue";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import CookieConsentStatus from "@/components/ui/CookieConsentStatus.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { openCookiePreferences } from "@/composables/useCookieConsentState";
import { buildContactLinks } from "@/constants/contactMeta";
import { isFirebaseAnalyticsEnabled } from "@/constants/firebase";
import {
  PRIVACY_PAGE,
  PRIVACY_PAGE_RESUME,
  type PrivacyBrowserRow,
  type PrivacyServiceItem,
} from "@/constants/privacyPage";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { isSentryEnabled } from "@/constants/sentry";
import { isResumeSurface } from "@/utils/publicSurface";

const page = computed(() => (isResumeSurface ? PRIVACY_PAGE_RESUME : PRIVACY_PAGE));
const contactLinks = buildContactLinks(RESUME_FALLBACK.links);

const browserRows = computed<PrivacyBrowserRow[]>(() => [
  ...page.value.browserRows,
  ...(isFirebaseAnalyticsEnabled ? [page.value.analyticsRow] : []),
  ...(isSentryEnabled ? [page.value.monitoringRow] : []),
]);

const processorServices = computed<PrivacyServiceItem[]>(() => [
  ...page.value.infrastructureServices,
  ...page.value.otherServices,
  ...(isFirebaseAnalyticsEnabled ? [page.value.analyticsService] : []),
  ...(isSentryEnabled ? [page.value.monitoringService] : []),
]);

const navLinks = computed(() => [
  { href: "#privacy-controls", label: "controls" },
  { href: "#privacy-browser", label: page.value.sections.browser },
  { href: "#privacy-server", label: page.value.sections.server },
  { href: "#privacy-other", label: page.value.sections.other },
  { href: "#privacy-contact", label: "rights & contact" },
]);

function categoryBadgeClass(category: PrivacyBrowserRow["category"]): string {
  switch (category) {
    case "necessary":
      return "border-status-success/40 bg-status-success/10 text-surface-light";
    case "on device":
      return "border-surface-border bg-surface-card text-surface-mid";
    case "analytics":
      return "border-accent-violet/40 bg-accent-violet/10 text-surface-light";
    case "monitoring":
      return "border-accent-coral/40 bg-accent-coral/10 text-surface-light";
  }
}

function openPreferences(): void {
  void openCookiePreferences();
}
</script>

<template>
  <PageShell
    :title="page.title"
    :breadcrumbs="[{ label: 'home', to: '/' }, { label: page.title }]"
    back-to="/"
    body-width="column"
    omit-heading
    padding-y="pt-2 pb-16 md:pb-20"
  >
    <div class="mx-auto w-full max-w-3xl space-y-8">
      <header class="space-y-4">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h1 class="text-2xl font-semibold tracking-tight text-surface-light sm:text-3xl">
            {{ page.title }}
          </h1>
          <p class="font-mono text-xs text-surface-muted">updated {{ page.updatedDate }}</p>
        </div>
        <p class="max-w-2xl leading-relaxed text-surface-sage">
          {{ page.intro }}
        </p>

        <div class="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <article
            v-for="item in page.highlights"
            :key="item.id"
            class="rounded-xl border border-surface-border bg-surface-card p-3.5"
          >
            <h2 class="text-xs font-semibold tracking-[0.16em] text-accent-coral uppercase">
              {{ item.label }}
            </h2>
            <p class="mt-1.5 text-xs leading-relaxed text-surface-sage">
              {{ item.detail }}
            </p>
          </article>
        </div>

        <nav aria-label="Privacy policy sections" class="flex flex-wrap gap-2 pt-1">
          <a
            v-for="link in navLinks"
            :key="link.href"
            :href="link.href"
            class="rounded-full border border-surface-border bg-surface-card px-3 py-1 text-xs text-surface-mid transition-colors hover:border-accent-coral/60 hover:text-surface-light"
          >
            {{ link.label }}
          </a>
        </nav>
      </header>

      <section
        id="privacy-controls"
        aria-labelledby="privacy-controls-heading"
        class="scroll-mt-40 rounded-xl border border-surface-border bg-surface-card p-4 sm:p-5 md:scroll-mt-44"
      >
        <div class="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2
              id="privacy-controls-heading"
              class="text-xs font-semibold tracking-[0.2em] text-tertiary uppercase"
            >
              {{ page.sections.controls }}
            </h2>
            <p class="mt-1.5 text-sm leading-relaxed text-surface-sage">
              <span v-if="isFirebaseAnalyticsEnabled && isSentryEnabled">
                {{ page.cookie.both }}
              </span>
              <span v-else-if="isFirebaseAnalyticsEnabled">
                {{ page.cookie.analytics }}
              </span>
              <span v-else-if="isSentryEnabled">
                {{ page.cookie.monitoring }}
              </span>
              <span v-else>{{ page.cookie.essential }}</span>
            </p>
          </div>
          <ToolbarPillButton :icon="false" class="w-auto shrink-0 gap-1.5" @click="openPreferences">
            <EyeIcon class-name="size-3.5 shrink-0" />
            cookie settings
          </ToolbarPillButton>
        </div>
        <div class="mt-3 border-t border-surface-border/70 pt-3">
          <CookieConsentStatus />
        </div>
      </section>

      <section
        id="privacy-browser"
        aria-labelledby="privacy-browser-heading"
        class="scroll-mt-40 space-y-3 md:scroll-mt-44"
      >
        <h2
          id="privacy-browser-heading"
          class="text-lg font-semibold tracking-tight text-accent-coral"
        >
          {{ page.sections.browser }}
        </h2>

        <div
          class="hidden overflow-hidden rounded-xl border border-surface-border bg-surface-card sm:block"
        >
          <table class="w-full text-left text-sm">
            <thead class="border-b border-surface-border text-xs text-surface-mid uppercase">
              <tr>
                <th
                  v-for="column in page.browserColumns"
                  :key="column"
                  scope="col"
                  class="px-4 py-2.5 font-medium"
                >
                  {{ column }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-surface-border/60 text-surface-sage">
              <tr v-for="row in browserRows" :key="row.name">
                <td class="px-4 py-3 align-top">
                  <span class="font-mono text-xs font-semibold text-surface-light">{{
                    row.name
                  }}</span>
                </td>
                <td class="px-4 py-3 align-top leading-relaxed">{{ row.purpose }}</td>
                <td class="px-4 py-3 align-top">
                  <span
                    class="inline-flex rounded-full border px-2 py-0.5 text-xs whitespace-nowrap"
                    :class="categoryBadgeClass(row.category)"
                  >
                    {{ row.category }}
                  </span>
                </td>
                <td class="px-4 py-3 align-top text-xs whitespace-nowrap text-surface-mid">
                  {{ row.duration }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="space-y-2.5 sm:hidden">
          <li
            v-for="row in browserRows"
            :key="row.name"
            class="rounded-xl border border-surface-border bg-surface-card p-3.5 text-sm"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="font-mono text-xs font-semibold text-surface-light">{{ row.name }}</span>
              <span
                class="inline-flex rounded-full border px-2 py-0.5 text-xs"
                :class="categoryBadgeClass(row.category)"
              >
                {{ row.category }}
              </span>
            </div>
            <p class="mt-2 leading-relaxed text-surface-sage">{{ row.purpose }}</p>
            <p class="mt-1.5 font-mono text-xs text-surface-muted">kept: {{ row.duration }}</p>
          </li>
        </ul>
      </section>

      <section
        id="privacy-server"
        aria-labelledby="privacy-server-heading"
        class="scroll-mt-40 space-y-3 md:scroll-mt-44"
      >
        <h2
          id="privacy-server-heading"
          class="text-lg font-semibold tracking-tight text-accent-coral"
        >
          {{ page.sections.server }}
        </h2>

        <div
          class="hidden overflow-hidden rounded-xl border border-surface-border bg-surface-card sm:block"
        >
          <table class="w-full text-left text-sm">
            <thead class="border-b border-surface-border text-xs text-surface-mid uppercase">
              <tr>
                <th
                  v-for="column in page.serverColumns"
                  :key="column"
                  scope="col"
                  class="px-4 py-2.5 font-medium"
                >
                  {{ column }}
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-surface-border/60 text-surface-sage">
              <tr v-for="row in page.serverRows" :key="row.name">
                <td class="px-4 py-3 align-top font-semibold text-surface-light whitespace-nowrap">
                  {{ row.name }}
                </td>
                <td class="px-4 py-3 align-top leading-relaxed">{{ row.stored }}</td>
                <td class="px-4 py-3 align-top text-xs whitespace-nowrap text-surface-mid">
                  {{ row.kept }}
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <ul class="space-y-2.5 sm:hidden">
          <li
            v-for="row in page.serverRows"
            :key="row.name"
            class="rounded-xl border border-surface-border bg-surface-card p-3.5 text-sm"
          >
            <div class="font-semibold text-surface-light">{{ row.name }}</div>
            <p class="mt-1.5 leading-relaxed text-surface-sage">{{ row.stored }}</p>
            <p class="mt-1.5 font-mono text-xs text-surface-muted">kept: {{ row.kept }}</p>
          </li>
        </ul>
      </section>

      <section
        id="privacy-other"
        aria-labelledby="privacy-other-heading"
        class="scroll-mt-40 space-y-3 md:scroll-mt-44"
      >
        <h2
          id="privacy-other-heading"
          class="text-lg font-semibold tracking-tight text-accent-coral"
        >
          {{ page.sections.other }}
        </h2>
        <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
          <article
            v-for="item in processorServices"
            :key="item.id"
            class="rounded-xl border border-surface-border bg-surface-card p-4 text-sm"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <a
                v-if="item.href"
                :href="item.href"
                target="_blank"
                rel="noopener noreferrer"
                class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >
                {{ item.label }}
              </a>
              <span v-else class="font-semibold text-surface-light">{{ item.label }}</span>
              <span
                class="rounded-full border border-surface-border px-2 py-0.5 font-mono text-[11px] text-surface-mid"
              >
                {{ item.badge }}
              </span>
            </div>
            <p class="mt-2 leading-relaxed text-surface-sage">
              {{ item.detail }}
            </p>
          </article>
        </div>
      </section>

      <section
        id="privacy-contact"
        aria-labelledby="privacy-contact-heading"
        class="scroll-mt-40 rounded-xl border border-surface-border bg-surface-card p-4 sm:p-5 md:scroll-mt-44"
      >
        <h2
          id="privacy-contact-heading"
          class="text-lg font-semibold tracking-tight text-accent-coral"
        >
          {{ page.contact.heading }}
        </h2>
        <ul class="mt-2.5 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-surface-sage">
          <li v-for="right in page.rights" :key="right">{{ right }}</li>
        </ul>
        <p class="mt-3 text-sm leading-relaxed text-surface-sage">
          {{ page.contact.body }}
        </p>
        <div class="mt-4 flex flex-wrap gap-3">
          <ContactLinkChip v-for="link in contactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>
  </PageShell>
</template>
