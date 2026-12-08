<script setup lang="ts">
import * as CookieConsent from "vanilla-cookieconsent";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { buildContactLinks } from "@/constants/contactMeta";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { isFirebaseAnalyticsEnabled } from "@/constants/firebase";
import { isSentryEnabled } from "@/constants/sentry";

const contactLinks = buildContactLinks(RESUME_FALLBACK.links);

function openPreferences(): void {
  CookieConsent.showPreferences();
}
</script>

<template>
  <PageShell
    title="privacy policy"
    :breadcrumbs="[{ label: 'home', to: '/' }, { label: 'privacy policy' }]"
    back-to="/"
    body-width="column"
    omit-heading
    padding-y="pt-2 pb-16 md:pb-20"
  >
    <div class="mx-auto w-full max-w-2xl">
      <header class="mb-10 text-center">
        <h1 class="text-2xl font-semibold tracking-tight text-surface-light">privacy policy</h1>
        <p class="mt-2 text-sm text-surface-muted">Last updated: 08.12.2026</p>
      </header>

      <section class="mb-10">
        <h2 class="mb-3 text-xl font-semibold text-accent-coral">what data is collected</h2>
        <p class="mb-3 leading-relaxed text-surface-sage">
          This site collects minimal data to keep things running and to understand how visitors use
          it.
        </p>
        <ul class="ml-2 list-inside list-disc space-y-1.5 text-surface-sage">
          <li>
            <strong class="text-surface-light">Authentication cookies</strong> — stored when you log
            in, used to keep your session active.
          </li>
          <li v-if="isFirebaseAnalyticsEnabled">
            <strong class="text-surface-light">Firebase Analytics</strong> — collects anonymous page
            view data (pages visited, time on site, general location). IP addresses are anonymized.
          </li>
          <li v-if="isSentryEnabled">
            <strong class="text-surface-light">Sentry</strong> — captures errors and performance data
            to help fix bugs. May collect IP address and browser info when an error occurs.
          </li>
          <li>
            <strong class="text-surface-light">Spotify now playing</strong> — when enabled, the
            portfolio may show the site owner's currently playing track title, artist, and album art
            via Spotify's API. Visitors do not sign in to Spotify.
          </li>
          <li>
            <strong class="text-surface-light">Date &amp; time &amp; location</strong> — city names
            you save are sent to this site's API to fetch local time and conditions (via wttr.in).
            Saved cities are stored in your browser for guests, or in your account when logged in.
            Browser location is never requested automatically.
          </li>
        </ul>
      </section>

      <section class="mb-10">
        <h2 class="mb-3 text-xl font-semibold text-accent-coral">cookies used</h2>
        <div class="overflow-x-auto">
          <table
            class="w-full overflow-hidden rounded-lg border border-surface-border text-left text-sm"
          >
            <thead class="bg-surface-card text-surface-mid">
              <tr>
                <th class="border-b border-surface-border px-4 py-2">Cookie</th>
                <th class="border-b border-surface-border px-4 py-2">Purpose</th>
                <th class="border-b border-surface-border px-4 py-2">Category</th>
                <th class="border-b border-surface-border px-4 py-2">Duration</th>
              </tr>
            </thead>
            <tbody class="text-surface-sage">
              <tr class="border-b border-surface-border">
                <td class="px-4 py-2 font-semibold text-surface-light">access_token</td>
                <td class="px-4 py-2">Signed-in session access JWT (HttpOnly).</td>
                <td class="px-4 py-2">Necessary</td>
                <td class="px-4 py-2">~30 minutes</td>
              </tr>
              <tr class="border-b border-surface-border">
                <td class="px-4 py-2 font-semibold text-surface-light">refresh_token</td>
                <td class="px-4 py-2">Keeps your session active after access expiry (HttpOnly).</td>
                <td class="px-4 py-2">Necessary</td>
                <td class="px-4 py-2">7 days</td>
              </tr>
              <tr class="border-b border-surface-border">
                <td class="px-4 py-2 font-semibold text-surface-light">cc_cookie</td>
                <td class="px-4 py-2">Stores your cookie consent preferences.</td>
                <td class="px-4 py-2">Necessary</td>
                <td class="px-4 py-2">6 months</td>
              </tr>
              <tr v-if="isFirebaseAnalyticsEnabled" class="border-b border-surface-border">
                <td class="px-4 py-2 font-semibold text-surface-light">_ga</td>
                <td class="px-4 py-2">Distinguishes unique visitors (Firebase Analytics).</td>
                <td class="px-4 py-2">Analytics</td>
                <td class="px-4 py-2">2 years</td>
              </tr>
              <tr v-if="isFirebaseAnalyticsEnabled" class="border-b border-surface-border">
                <td class="px-4 py-2 font-semibold text-surface-light">_gid</td>
                <td class="px-4 py-2">Distinguishes unique visitors (Firebase Analytics).</td>
                <td class="px-4 py-2">Analytics</td>
                <td class="px-4 py-2">24 hours</td>
              </tr>
              <tr v-if="isSentryEnabled">
                <td class="px-4 py-2 font-semibold text-surface-light">sentry-*</td>
                <td class="px-4 py-2">Error tracking and performance monitoring.</td>
                <td class="px-4 py-2">Analytics</td>
                <td class="px-4 py-2">Session</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="mb-10">
        <h2 class="mb-3 text-xl font-semibold text-accent-coral">your choices</h2>
        <p class="leading-relaxed text-surface-sage">
          You can change your cookie preferences at any time:
        </p>
        <div class="mt-3">
          <ToolbarPillButton :icon="false" class="w-auto gap-1.5" @click="openPreferences">
            <EyeIcon class-name="size-3.5 shrink-0" />
            cookie settings
          </ToolbarPillButton>
        </div>
        <p class="mt-3 text-sm leading-relaxed text-surface-sage">
          <span v-if="isFirebaseAnalyticsEnabled && isSentryEnabled">
            Analytics and error monitoring only run if you've given consent.
          </span>
          <span v-else-if="isFirebaseAnalyticsEnabled">
            Analytics only runs if you've given consent.
          </span>
          <span v-else-if="isSentryEnabled">
            Error monitoring only runs if you've given consent.
          </span>
          <span v-else> Optional analytics and error monitoring are currently disabled.</span>
        </p>
      </section>

      <section class="mb-10">
        <h2 class="mb-3 text-xl font-semibold text-accent-coral">third parties</h2>
        <ul class="ml-2 list-inside list-disc space-y-1.5 text-surface-sage">
          <li v-if="isFirebaseAnalyticsEnabled">
            <a
              href="https://policies.google.com/privacy"
              target="_blank"
              rel="noopener noreferrer"
              class="text-accent-coral transition-colors hover:text-accent-violet"
              >Firebase Analytics</a
            >
            — used for anonymous usage statistics.
          </li>
          <li v-if="isSentryEnabled">
            <a
              href="https://sentry.io/privacy/"
              target="_blank"
              rel="noopener noreferrer"
              class="text-accent-coral transition-colors hover:text-accent-violet"
              >Sentry</a
            >
            — used for error and performance monitoring.
          </li>
          <li>
            <a
              href="https://www.spotify.com/legal/privacy-policy/"
              target="_blank"
              rel="noopener noreferrer"
              class="text-accent-coral transition-colors hover:text-accent-violet"
              >Spotify API</a
            >
            — now-playing metadata for the site owner only (proxied through this site; visitors do not
            authenticate with Spotify).
          </li>
          <li>
            <a
              href="https://wttr.in/:help"
              target="_blank"
              rel="noopener noreferrer"
              class="text-accent-coral transition-colors hover:text-accent-violet"
              >wttr.in</a
            >
            — weather and local time for cities you look up (requests are proxied through this site's
            API; your browser does not call wttr.in directly).
          </li>
        </ul>
      </section>

      <section class="mb-4 pb-12 md:pb-16">
        <h2 class="mb-3 text-xl font-semibold text-accent-coral">contact</h2>
        <p class="mb-3 leading-relaxed text-surface-sage">
          Questions about this policy? Reach out through any of these:
        </p>
        <div class="flex flex-wrap gap-4">
          <ContactLinkChip v-for="link in contactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>
  </PageShell>
</template>
