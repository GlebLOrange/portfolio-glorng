<script setup lang="ts">
import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import CookieConsentStatus from "@/components/ui/CookieConsentStatus.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { openCookiePreferences } from "@/composables/useCookieConsentState";
import { buildContactLinks } from "@/constants/contactMeta";
import { isFirebaseAnalyticsEnabled } from "@/constants/firebase";
import { PRIVACY_PAGE } from "@/constants/privacyPage";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { isSentryEnabled } from "@/constants/sentry";

const contactLinks = buildContactLinks(RESUME_FALLBACK.links);

function openPreferences(): void {
  void openCookiePreferences();
}
</script>

<template>
  <PageShell
    :title="PRIVACY_PAGE.title"
    :breadcrumbs="[{ label: 'home', to: '/' }, { label: PRIVACY_PAGE.title }]"
    back-to="/"
    body-width="column"
    omit-heading
    padding-y="pt-2 pb-16 md:pb-20"
  >
    <div class="mx-auto w-full max-w-2xl">
      <header class="mb-6">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h1 class="text-2xl font-semibold tracking-tight text-surface-light">
            {{ PRIVACY_PAGE.title }}
          </h1>
          <p class="text-sm text-surface-muted">updated {{ PRIVACY_PAGE.updatedDate }}</p>
        </div>
        <p class="mt-3 leading-relaxed text-surface-sage">
          {{ PRIVACY_PAGE.intro }}
        </p>
      </header>

      <div class="mb-10">
        <div class="flex flex-wrap items-center gap-3">
          <ToolbarPillButton :icon="false" class="w-auto gap-1.5" @click="openPreferences">
            <EyeIcon class-name="size-3.5 shrink-0" />
            cookie settings
          </ToolbarPillButton>
          <CookieConsentStatus />
        </div>
        <p class="mt-3 text-sm leading-relaxed text-surface-sage">
          <span v-if="isFirebaseAnalyticsEnabled && isSentryEnabled">
            {{ PRIVACY_PAGE.cookie.both }}
          </span>
          <span v-else-if="isFirebaseAnalyticsEnabled">
            {{ PRIVACY_PAGE.cookie.analytics }}
          </span>
          <span v-else-if="isSentryEnabled">
            {{ PRIVACY_PAGE.cookie.monitoring }}
          </span>
          <span v-else>{{ PRIVACY_PAGE.cookie.essential }}</span>
        </p>
      </div>

      <section class="mb-10" aria-labelledby="privacy-browser">
        <h2 id="privacy-browser" class="mb-3 text-xl font-semibold text-accent-coral">
          {{ PRIVACY_PAGE.sections.browser }}
        </h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="text-surface-mid">
              <tr>
                <th
                  v-for="(column, index) in PRIVACY_PAGE.browserColumns"
                  :key="column"
                  scope="col"
                  class="border-b border-surface-border py-2 font-medium"
                  :class="index < PRIVACY_PAGE.browserColumns.length - 1 ? 'pr-3' : ''"
                >
                  {{ column }}
                </th>
              </tr>
            </thead>
            <tbody class="text-surface-sage">
              <tr
                v-for="row in PRIVACY_PAGE.browserRows"
                :key="row.name"
                class="border-b border-surface-border/60"
              >
                <td class="py-2.5 pr-3 font-semibold text-surface-light">{{ row.name }}</td>
                <td class="py-2.5 pr-3">{{ row.purpose }}</td>
                <td class="py-2.5 pr-3">{{ row.category }}</td>
                <td class="py-2.5">{{ row.duration }}</td>
              </tr>
              <tr v-if="isFirebaseAnalyticsEnabled" class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">
                  {{ PRIVACY_PAGE.analyticsRow.name }}
                </td>
                <td class="py-2.5 pr-3">{{ PRIVACY_PAGE.analyticsRow.purpose }}</td>
                <td class="py-2.5 pr-3">{{ PRIVACY_PAGE.analyticsRow.category }}</td>
                <td class="py-2.5">{{ PRIVACY_PAGE.analyticsRow.duration }}</td>
              </tr>
              <tr v-if="isSentryEnabled">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">
                  {{ PRIVACY_PAGE.monitoringRow.name }}
                </td>
                <td class="py-2.5 pr-3">{{ PRIVACY_PAGE.monitoringRow.purpose }}</td>
                <td class="py-2.5 pr-3">{{ PRIVACY_PAGE.monitoringRow.category }}</td>
                <td class="py-2.5">{{ PRIVACY_PAGE.monitoringRow.duration }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="mb-10" aria-labelledby="privacy-server">
        <h2 id="privacy-server" class="mb-3 text-xl font-semibold text-accent-coral">
          {{ PRIVACY_PAGE.sections.server }}
        </h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="text-surface-mid">
              <tr>
                <th
                  v-for="(column, index) in PRIVACY_PAGE.serverColumns"
                  :key="column"
                  scope="col"
                  class="border-b border-surface-border py-2 font-medium"
                  :class="index < PRIVACY_PAGE.serverColumns.length - 1 ? 'pr-3' : ''"
                >
                  {{ column }}
                </th>
              </tr>
            </thead>
            <tbody class="text-surface-sage">
              <tr
                v-for="(row, index) in PRIVACY_PAGE.serverRows"
                :key="row.name"
                :class="
                  index < PRIVACY_PAGE.serverRows.length - 1
                    ? 'border-b border-surface-border/60'
                    : ''
                "
              >
                <td class="py-2.5 pr-3 font-semibold text-surface-light">{{ row.name }}</td>
                <td class="py-2.5 pr-3">{{ row.stored }}</td>
                <td class="py-2.5">{{ row.kept }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="mb-10" aria-labelledby="privacy-other">
        <h2 id="privacy-other" class="mb-3 text-xl font-semibold text-accent-coral">
          {{ PRIVACY_PAGE.sections.other }}
        </h2>
        <ul class="space-y-3 text-sm leading-relaxed text-surface-sage">
          <li v-for="item in PRIVACY_PAGE.otherServices" :key="item.id">
            <a
              v-if="item.href"
              :href="item.href"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >{{ item.label }}</a
            >
            <span v-else class="font-semibold text-surface-light">{{ item.label }}</span>
            — {{ item.detail }}
          </li>
          <li v-if="isFirebaseAnalyticsEnabled">
            <a
              :href="PRIVACY_PAGE.analyticsService.href"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >{{ PRIVACY_PAGE.analyticsService.label }}</a
            >
            — {{ PRIVACY_PAGE.analyticsService.detail }}
          </li>
          <li v-if="isSentryEnabled">
            <a
              :href="PRIVACY_PAGE.monitoringService.href"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >{{ PRIVACY_PAGE.monitoringService.label }}</a
            >
            — {{ PRIVACY_PAGE.monitoringService.detail }}
          </li>
        </ul>
      </section>

      <section class="mb-4 pb-12 md:pb-16" aria-labelledby="privacy-contact">
        <h2 id="privacy-contact" class="mb-3 text-xl font-semibold text-accent-coral">
          {{ PRIVACY_PAGE.contact.heading }}
        </h2>
        <p class="mb-3 leading-relaxed text-surface-sage">
          {{ PRIVACY_PAGE.contact.body }}
        </p>
        <div class="flex flex-wrap gap-4">
          <ContactLinkChip v-for="link in contactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>
  </PageShell>
</template>
