<script setup lang="ts">
import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import CookieConsentStatus from "@/components/ui/CookieConsentStatus.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { openCookiePreferences } from "@/composables/useCookieConsentState";
import { buildContactLinks } from "@/constants/contactMeta";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { isFirebaseAnalyticsEnabled } from "@/constants/firebase";
import { isSentryEnabled } from "@/constants/sentry";

const contactLinks = buildContactLinks(RESUME_FALLBACK.links);

function openPreferences(): void {
  void openCookiePreferences();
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
      <header class="mb-6">
        <div class="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
          <h1 class="text-2xl font-semibold tracking-tight text-surface-light">privacy policy</h1>
          <p class="text-sm text-surface-muted">updated 08.12.2026</p>
        </div>
        <p class="mt-3 leading-relaxed text-surface-sage">
          This portfolio is run by one operator. Visitors browse without an account. Signed-in use is
          for the operator (and any accounts they create); that stores more on this server.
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
            Analytics and error monitoring only run if you've given consent.
          </span>
          <span v-else-if="isFirebaseAnalyticsEnabled">
            Analytics only runs if you've given consent.
          </span>
          <span v-else-if="isSentryEnabled">
            Error monitoring only runs if you've given consent.
          </span>
          <span v-else>This build uses essential cookies only.</span>
        </p>
      </div>

      <section class="mb-10" aria-labelledby="privacy-browser">
        <h2 id="privacy-browser" class="mb-3 text-xl font-semibold text-accent-coral">
          this browser
        </h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="text-surface-mid">
              <tr>
                <th class="border-b border-surface-border py-2 pr-3 font-medium">name</th>
                <th class="border-b border-surface-border py-2 pr-3 font-medium">purpose</th>
                <th class="border-b border-surface-border py-2 pr-3 font-medium">category</th>
                <th class="border-b border-surface-border py-2 font-medium">duration</th>
              </tr>
            </thead>
            <tbody class="text-surface-sage">
              <tr class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">access_token</td>
                <td class="py-2.5 pr-3">Signed-in session access JWT (HttpOnly).</td>
                <td class="py-2.5 pr-3">necessary</td>
                <td class="py-2.5">default 30 minutes</td>
              </tr>
              <tr class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">refresh_token</td>
                <td class="py-2.5 pr-3">Keeps your session active after access expiry (HttpOnly).</td>
                <td class="py-2.5 pr-3">necessary</td>
                <td class="py-2.5">default 7 days</td>
              </tr>
              <tr class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">cc_cookie</td>
                <td class="py-2.5 pr-3">Stores your cookie consent preferences.</td>
                <td class="py-2.5 pr-3">necessary</td>
                <td class="py-2.5">about 6 months</td>
              </tr>
              <tr class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">local notes</td>
                <td class="py-2.5 pr-3">
                  Theme, guest weather cities, guest QR codes, and guest short links in localStorage.
                  Logged-in weather cities move to the account instead.
                </td>
                <td class="py-2.5 pr-3">on device</td>
                <td class="py-2.5">until you clear them</td>
              </tr>
              <tr
                v-if="isFirebaseAnalyticsEnabled"
                class="border-b border-surface-border/60"
              >
                <td class="py-2.5 pr-3 font-semibold text-surface-light">_ga / _gid</td>
                <td class="py-2.5 pr-3">
                  Distinguishes unique visitors (Firebase Analytics). Loads only after analytics
                  consent.
                </td>
                <td class="py-2.5 pr-3">analytics</td>
                <td class="py-2.5">2 years / 24 hours</td>
              </tr>
              <tr v-if="isSentryEnabled">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">
                  sentry-* / sentryReplaySession
                </td>
                <td class="py-2.5 pr-3">
                  Error tracking and performance monitoring (cookies / sessionStorage). Loads only
                  after monitoring consent.
                </td>
                <td class="py-2.5 pr-3">monitoring</td>
                <td class="py-2.5">session</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="mb-10" aria-labelledby="privacy-server">
        <h2 id="privacy-server" class="mb-3 text-xl font-semibold text-accent-coral">
          this server
        </h2>
        <div class="overflow-x-auto">
          <table class="w-full text-left text-sm">
            <thead class="text-surface-mid">
              <tr>
                <th class="border-b border-surface-border py-2 pr-3 font-medium">name</th>
                <th class="border-b border-surface-border py-2 pr-3 font-medium">what is stored</th>
                <th class="border-b border-surface-border py-2 font-medium">kept</th>
              </tr>
            </thead>
            <tbody class="text-surface-sage">
              <tr class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">account</td>
                <td class="py-2.5 pr-3">
                  Email, display name, timezone, preferences, and password hash for signed-in users.
                </td>
                <td class="py-2.5">until the account is deleted</td>
              </tr>
              <tr class="border-b border-surface-border/60">
                <td class="py-2.5 pr-3 font-semibold text-surface-light">messages</td>
                <td class="py-2.5 pr-3">
                  Feedback submissions: email, theme, message text, status, and timestamps.
                </td>
                <td class="py-2.5">until deleted by the operator</td>
              </tr>
              <tr>
                <td class="py-2.5 pr-3 font-semibold text-surface-light">rate limits</td>
                <td class="py-2.5 pr-3">
                  Client IP used as a Redis key to throttle abuse. Not a visitor profile.
                </td>
                <td class="py-2.5">short windows (minutes to hours)</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section class="mb-10" aria-labelledby="privacy-other">
        <h2 id="privacy-other" class="mb-3 text-xl font-semibold text-accent-coral">
          other services
        </h2>
        <ul class="space-y-3 text-sm leading-relaxed text-surface-sage">
          <li>
            <a
              href="https://www.spotify.com/legal/privacy-policy/"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >Spotify</a
            >
            — now-playing title, artist, and album art for the site owner only (proxied through this
            site; visitors do not sign in to Spotify).
          </li>
          <li>
            <a
              href="https://wttr.in/:help"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >wttr.in</a
            >
            — weather and local time for cities you look up (proxied through this site's API; your
            browser does not call wttr.in directly).
          </li>
          <li>
            <span class="font-semibold text-surface-light">donations</span>
            — payment buttons may send you to Stripe, PayPal, or Patreon. Card data stays with those
            providers; this site does not store donation payment details.
          </li>
          <li v-if="isFirebaseAnalyticsEnabled">
            <a
              href="https://policies.google.com/privacy"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >Firebase Analytics</a
            >
            — anonymous usage statistics, only after analytics consent.
          </li>
          <li v-if="isSentryEnabled">
            <a
              href="https://sentry.io/privacy/"
              target="_blank"
              rel="noopener noreferrer"
              class="font-semibold text-accent-coral transition-colors hover:text-accent-violet"
              >Sentry</a
            >
            — error and performance monitoring, only after monitoring consent.
          </li>
        </ul>
      </section>

      <section class="mb-4 pb-12 md:pb-16" aria-labelledby="privacy-contact">
        <h2 id="privacy-contact" class="mb-3 text-xl font-semibold text-accent-coral">
          ask for a change
        </h2>
        <p class="mb-3 leading-relaxed text-surface-sage">
          Contact is how to ask for deletion or a change to feedback or account data.
        </p>
        <div class="flex flex-wrap gap-4">
          <ContactLinkChip v-for="link in contactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>
  </PageShell>
</template>
