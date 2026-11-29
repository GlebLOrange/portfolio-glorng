<script setup lang="ts">
import { computed, nextTick, onMounted, reactive, ref, watch } from "vue";
import { RouterLink, useRoute, useRouter } from "vue-router";

import ToolIcon from "@/components/icons/ToolIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import ToolsCatalogSection from "@/components/tools/ToolsCatalogSection.vue";
import ToolTileGrid from "@/components/tools/ToolTileGrid.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { usePermissions } from "@/composables/usePermissions";
import { weatherLookupUrl } from "@/composables/useWeatherLookup";
import { visibleSmallToolTabs } from "@/constants/smallToolTabs";
import { actionFamilyClass, FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import { publicTileBlurbForSlug } from "@/constants/toolIntros";
import {
  ADMIN_HUB_SERVICE_SLUGS,
  PLATFORM_SERVICES,
  publicToolsAsServices,
  resolveToolRoute,
  TOOLS_PAGE_EXTRA_SLUGS,
  type PlatformService,
} from "@/platform/services";
import type { WeatherData } from "@/types";
import { isAiChatEnabled, isExpensesEnabled } from "@/utils/featureFlags";
import { prefetchRoute } from "@/utils/routePrefetch";
import {
  groupServicesForToolsPage,
  toolsPageChipForSlug,
  withoutUtilsTabPeers,
  type ToolsPageSection,
} from "@/utils/toolsPageGroups";

const route = useRoute();
const router = useRouter();
const { can, canAccess, isSuperuser } = usePermissions();

/** Page-local warm wash for the Figma tools lab band. */
const DEMO_SURFACE =
  "overflow-hidden rounded-3xl border border-orange-200/60 bg-gradient-to-br from-neutral-50 via-white to-orange-50 shadow-sm";
const DEMO_CARD =
  "rounded-2xl border border-orange-200/50 bg-white/80 p-4";
const DEMO_LINK =
  "inline-flex min-h-11 items-center rounded-lg border border-orange-200/80 bg-white px-4 text-sm font-medium text-stone-700 transition-colors hover:border-orange-300 hover:text-stone-900 outline-none focus-visible:ring-2 focus-visible:ring-orange-400/50";
const DEMO_SELECT =
  "min-h-11 w-full rounded-lg border border-orange-200/70 bg-white px-2 text-sm text-stone-900 outline-none focus-visible:ring-2 focus-visible:ring-orange-400/50";

const browserPassword = ref("");
const qrText = ref("https://glorng.dev");
const calcA = ref(12);
const calcB = ref(3);
const calcOp = ref<"+" | "-" | "*" | "/">("*");
const calculatorResult = ref<number | null>(null);
const weatherQuery = ref("Wroclaw");
const weatherData = ref<WeatherData | null>(null);
const serverPassword = ref("");
const calculatorAction = useApiAction({ silent: true, logContext: "tools-demo:calculator" });
const weatherAction = useApiAction({ silent: true, logContext: "tools-demo:weather" });
const passwordApiAction = useApiAction({ silent: true, logContext: "tools-demo:password" });

/** Mobile / narrow viewport — sections start collapsed until the user opens them. */
const isNarrow = useMediaQuery("(max-width: 767px)");

type NoticeKey = "expenses" | "aichat" | "access";

/** Redirect notices (`?expenses=off`, `?aichat=off`, `?access=denied`). */
const NOTICES: { key: NoticeKey; value: string; text: string }[] = [
  { key: "expenses", value: "off", text: "Expenses are turned off on this deploy." },
  { key: "aichat", value: "off", text: "AI chat is turned off on this deploy." },
  {
    key: "access",
    value: "denied",
    text: "You do not have access to that admin tool. Pick something below, or ask the site owner.",
  },
];

const activeNotices = computed(() =>
  NOTICES.filter((notice) => String(route.query[notice.key] ?? "") === notice.value),
);

function dismissNotice(key: NoticeKey): void {
  const query = { ...route.query };
  delete query[key];
  void router.replace({ query });
}

/** Public + capability extras + (superuser-only) admin hub tiles — one list, slug-deduped. */
const visibleTools = computed((): PlatformService[] => {
  const bySlug = new Map<string, PlatformService>();

  for (const tool of publicToolsAsServices()) {
    if (tool.slug === "expenses" && !isExpensesEnabled()) continue;
    bySlug.set(tool.slug, tool);
  }

  for (const tool of PLATFORM_SERVICES) {
    if (!TOOLS_PAGE_EXTRA_SLUGS.has(tool.slug)) continue;
    if (tool.slug === "expenses" && !isExpensesEnabled()) continue;
    if (!canAccess(tool.slug)) continue;
    bySlug.set(tool.slug, tool);
  }

  if (isSuperuser.value) {
    for (const tool of PLATFORM_SERVICES) {
      if (!ADMIN_HUB_SERVICE_SLUGS.has(tool.slug)) continue;
      if (tool.slug === "ai-chat" && !isAiChatEnabled()) continue;
      if (!tool.adminRoute) continue;
      if (bySlug.has(tool.slug)) continue;
      bySlug.set(tool.slug, tool);
    }
  }

  return [...bySlug.values()];
});

const sections = computed(() => groupServicesForToolsPage(visibleTools.value));

const tileSections = computed(() =>
  sections.value
    .filter((section) => section.category !== "utils")
    .map((section) => ({
      ...section,
      // Duplicate remover: utils pills must not also appear as content/server tiles.
      services: withoutUtilsTabPeers(section.services),
    }))
    .filter((section) => section.services.length > 0),
);

/** Utils catalog pills — each opens a standalone PageShell page. */
const utilsTabs = computed(() =>
  visibleSmallToolTabs({
    canAccess,
    isSuperuser: isSuperuser.value,
    aiChatEnabled: isAiChatEnabled(),
  }),
);

const utilsSectionCount = computed(() => utilsTabs.value.length);
const showUtilsSection = computed(() => utilsTabs.value.length > 0);

const hasAnyTools = computed(
  () => showUtilsSection.value || tileSections.value.some((section) => section.services.length > 0),
);

/** Manual open overrides; cleared when viewport band changes. */
const sectionOpenOverrides = reactive<Record<string, boolean>>({});

/** Open-state memory per viewport band. */
const OPEN_STORAGE_PREFIX = "tools:open-sections:";

function openStorageKey(): string {
  return `${OPEN_STORAGE_PREFIX}${isNarrow.value ? "narrow" : "wide"}`;
}

function readStoredOpen(): Record<string, boolean> {
  try {
    const raw = sessionStorage.getItem(openStorageKey());
    const parsed: unknown = raw ? JSON.parse(raw) : null;
    if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) return {};
    return Object.fromEntries(
      Object.entries(parsed as Record<string, unknown>).filter(
        (entry): entry is [string, boolean] =>
          /^[a-z0-9-]{1,32}$/.test(entry[0]) && typeof entry[1] === "boolean",
      ),
    );
  } catch {
    return {};
  }
}

function persistOpen(): void {
  try {
    sessionStorage.setItem(openStorageKey(), JSON.stringify({ ...sectionOpenOverrides }));
  } catch {
    /* storage full / disabled — memory is best-effort */
  }
}

function resetOverrides(): void {
  for (const key of Object.keys(sectionOpenOverrides)) {
    delete sectionOpenOverrides[key];
  }
  Object.assign(sectionOpenOverrides, readStoredOpen());
}

watch(isNarrow, resetOverrides);
resetOverrides();

function defaultSectionOpen(id: string): boolean {
  // Desktop: all open. Mobile: utils open (quick pills), the rest collapsed.
  return !isNarrow.value || id === "utils";
}

function isSectionOpen(id: string): boolean {
  if (id in sectionOpenOverrides) return sectionOpenOverrides[id]!;
  return defaultSectionOpen(id);
}

/** All rendered section ids (utils first) — used to validate #hash jumps. */
const sectionIds = computed((): string[] => [
  ...(showUtilsSection.value ? ["utils"] : []),
  ...tileSections.value.map((section) => section.category),
]);

function onSectionToggle(id: string, open: boolean): void {
  if (open === isSectionOpen(id)) return; // native toggle echo of a controlled change
  sectionOpenOverrides[id] = open;
  persistOpen();
  // Calm URL: toggling never rewrites the hash; only inbound #section links jump.
}

function jumpToSection(id: string): void {
  if (!sectionIds.value.includes(id)) return;
  if (!isSectionOpen(id)) onSectionToggle(id, true);
  void nextTick(() => {
    const el = document.getElementById(id);
    if (!el) return;
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    el.scrollIntoView?.({ behavior: reduce ? "auto" : "smooth", block: "start" });
    el.querySelector<HTMLElement>("summary")?.focus({ preventScroll: true });
  });
}

const PREFETCH_SLUGS = new Set([
  "weather",
  "calculator",
  "password-generator",
  "qr-generator",
  "url-shortener",
]);

function onPillIntent(tab: { id: string; to: Parameters<typeof prefetchRoute>[1] }): void {
  if (PREFETCH_SLUGS.has(tab.id)) prefetchRoute(router, tab.to);
}

function hashSectionId(hash: string | undefined): string {
  return (hash ?? "").replace(/^#/, "").slice(0, 32);
}

onMounted(() => {
  void primeDemos();
  const id = hashSectionId(route.hash);
  if (id) jumpToSection(id);
});

/** External hash navigation (link click / back-forward) — toggles never write the hash. */
watch(
  () => route.hash,
  (hash) => {
    const id = hashSectionId(hash);
    if (id) jumpToSection(id);
  },
);

function toolRoute(tool: PlatformService): string {
  return resolveToolRoute(tool, can);
}

function sectionCount(section: ToolsPageSection): number {
  return section.services.length;
}

function tabPillClass(): string {
  return `${actionFamilyClass("1xx", false)} min-h-11`;
}

function createBrowserPassword(length = 16): string {
  const alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789!@#$%^&*";
  const bytes = new Uint32Array(length);
  globalThis.crypto.getRandomValues(bytes);
  return Array.from(bytes, (value) => alphabet[value % alphabet.length]).join("");
}

function regenerateBrowserPassword(): void {
  browserPassword.value = createBrowserPassword();
}

const qrCells = computed(() => {
  let seed = 0;
  for (const char of qrText.value) {
    seed = (seed * 31 + char.charCodeAt(0)) >>> 0;
  }
  return Array.from({ length: 81 }, (_, index) => {
    const row = Math.floor(index / 9);
    const col = index % 9;
    const finder = (row < 2 && col < 2) || (row < 2 && col > 6) || (row > 6 && col < 2);
    const shifted = (seed >>> (index % 16)) ^ (index * 1103515245);
    return finder || shifted % 3 === 0;
  });
});

const weatherSummary = computed(() => {
  const current = weatherData.value?.current_condition?.[0];
  const area = weatherData.value?.nearest_area?.[0];
  const timezone = weatherData.value?.time_zone?.[0];
  if (!current || !area) return "No weather result yet.";
  const city = area.areaName?.[0]?.value ?? weatherQuery.value.trim();
  const country = area.country?.[0]?.value ?? "";
  const observedAt = timezone?.datetime ?? current.localObsDateTime ?? "local time unavailable";
  const desc = current.weatherDesc?.[0]?.value ?? "Unknown";
  return `${city}${country ? `, ${country}` : ""} · ${current.temp_C}°C · ${desc} · ${observedAt}`;
});

async function runCalculatorDemo(): Promise<void> {
  const result = await calculatorAction.run(
    () =>
      api.post<{ result: number }>("/tools/calculator", {
        a: Number(calcA.value),
        b: Number(calcB.value),
        op: calcOp.value,
      }),
    { errorFallback: "Failed to calculate" },
  );
  if (result) calculatorResult.value = result.data.result;
}

async function runWeatherDemo(): Promise<void> {
  const query = weatherQuery.value.trim();
  if (!query) return;
  const result = await weatherAction.run(
    () => api.get<WeatherData>(weatherLookupUrl(query)),
    { errorFallback: "Failed to load weather" },
  );
  if (result) weatherData.value = result.data;
}

async function runPasswordApiDemo(): Promise<void> {
  const result = await passwordApiAction.run(
    () =>
      api.post<{ password: string }>("/tools/password-generator", {
        length: 16,
        uppercase: true,
        lowercase: true,
        digits: true,
        symbols: true,
        exclude_ambiguous: false,
      }),
    { errorFallback: "Failed to generate password" },
  );
  if (result) serverPassword.value = result.data.password;
}

async function primeDemos(): Promise<void> {
  regenerateBrowserPassword();
  await Promise.all([runCalculatorDemo(), runWeatherDemo(), runPasswordApiDemo()]);
}
</script>

<template>
  <!-- Casing: lowercase labels are the site voice (nav, breadcrumbs, pills); notices stay sentence case. -->
  <PageShell
    title="tools"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }]"
    back-to="/"
    body-width="column"
  >
    <div
      v-for="notice in activeNotices"
      :key="notice.key"
      class="mb-4 flex items-start gap-2 rounded-xl border border-transparent bg-surface-card px-3 py-2 text-sm text-surface-sage"
      role="status"
      :data-notice="notice.key"
    >
      <p class="min-w-0 flex-1">{{ notice.text }}</p>
      <button
        type="button"
        class="-my-1 -mr-1 grid size-8 shrink-0 place-items-center rounded-md text-text-muted outline-none hover:text-surface-light focus-visible:ring-2"
        :class="FOCUS_RING_DEFAULT"
        aria-label="dismiss notice"
        @click="dismissNotice(notice.key)"
      >
        <span aria-hidden="true">×</span>
      </button>
    </div>

    <EmptyState v-if="!hasAnyTools" description="no tools available right now.">
      <template #action>
        <RouterLink
          to="/"
          class="inline-flex min-h-11 items-center rounded-lg bg-accent-coral px-4 text-sm font-semibold text-on-accent outline-none focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
          >back to portfolio</RouterLink
        >
      </template>
    </EmptyState>
    <div v-else class="space-y-4">
      <section :class="DEMO_SURFACE">
        <div class="border-b border-orange-200/60 bg-orange-50/40 px-5 py-4 sm:px-6">
          <p class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">
            live showcase
          </p>
          <div class="mt-2 flex flex-col gap-2 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <h2 class="text-pretty text-2xl font-bold tracking-tight text-stone-950">
                Figma-style tools lab
              </h2>
              <p class="mt-1 max-w-3xl text-sm leading-6 text-stone-600">
                A public demo band wired to real routes. Some demos compute in the browser, while
                others hit the same `/api` endpoints used by the standalone tools.
              </p>
            </div>
            <div class="flex flex-wrap gap-2 text-xs text-stone-600">
              <span class="rounded-full bg-orange-50 px-3 py-1 text-orange-800">public</span>
              <span class="rounded-full bg-orange-100 px-3 py-1 text-orange-800">real API</span>
              <span class="rounded-full bg-white px-3 py-1 text-stone-600">frontend + backend</span>
            </div>
          </div>
        </div>

        <div class="space-y-8 px-5 py-5 sm:px-6">
          <div>
            <div class="mb-4 flex items-center gap-3">
              <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
              <h3 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">
                in the browser
              </h3>
            </div>
            <div class="grid gap-4 lg:grid-cols-2">
              <article :class="DEMO_CARD">
                <div class="flex items-start justify-between gap-3">
                  <div>
                    <h4 class="text-base font-semibold text-stone-900">password generator preview</h4>
                    <p class="mt-1 text-sm leading-6 text-stone-600">
                      Fast local preview for the layout. The dedicated page still offers the full
                      API-backed tool.
                    </p>
                  </div>
                  <span class="rounded-full bg-orange-50 px-2.5 py-1 text-xs font-medium text-orange-800">
                    frontend
                  </span>
                </div>
                <div
                  class="mt-4 rounded-xl border border-orange-200/50 bg-orange-50/30 px-4 py-3 font-mono text-sm text-stone-900"
                  role="status"
                >
                  <span v-if="browserPassword">{{ browserPassword }}</span>
                  <span v-else class="text-stone-500">generating…</span>
                </div>
                <div class="mt-4 flex flex-wrap gap-3">
                  <BaseButton variant="primary" :icon="false" @click="regenerateBrowserPassword">
                    regenerate
                  </BaseButton>
                  <RouterLink to="/password-generator" :class="DEMO_LINK">
                    open full tool
                  </RouterLink>
                </div>
              </article>

              <article :class="DEMO_CARD">
                <div class="flex items-start justify-between gap-3">
                  <div>
                    <h4 class="text-base font-semibold text-stone-900">QR preview</h4>
                    <p class="mt-1 text-sm leading-6 text-stone-600">
                      Lightweight local preview for the public QR tool before you jump into the full
                      editor.
                    </p>
                  </div>
                  <span class="rounded-full bg-orange-50 px-2.5 py-1 text-xs font-medium text-orange-800">
                    frontend
                  </span>
                </div>
                <div class="mt-4 flex flex-col gap-4 sm:flex-row sm:items-start">
                  <div
                    class="grid grid-cols-9 gap-1 rounded-2xl border border-orange-200/50 bg-white p-3"
                    aria-hidden="true"
                  >
                    <span
                      v-for="(cell, index) in qrCells"
                      :key="index"
                      class="h-2.5 w-2.5 rounded-[2px]"
                      :class="cell ? 'bg-stone-900' : 'bg-stone-100'"
                    />
                  </div>
                  <div class="min-w-0 flex-1">
                    <BaseInput
                      v-model="qrText"
                      name="qr-text"
                      autocomplete="off"
                      label="text"
                      aria-label="qr preview text"
                      placeholder="https://glorng.dev"
                    />
                    <RouterLink to="/qr-generator" :class="['mt-3', DEMO_LINK]">
                      open full tool
                    </RouterLink>
                  </div>
                </div>
              </article>
            </div>
          </div>

          <div>
            <div class="mb-4 flex items-center gap-3">
              <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
              <h3 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">
                through the API
              </h3>
            </div>
            <div class="grid gap-4 xl:grid-cols-3">
              <article :class="DEMO_CARD">
                <div class="flex items-start justify-between gap-3">
                  <div>
                    <h4 class="text-base font-semibold text-stone-900">calculator</h4>
                    <p class="mt-1 text-sm leading-6 text-stone-600">
                      POST to the public calculator endpoint.
                    </p>
                  </div>
                  <span class="rounded-full bg-orange-100 px-2.5 py-1 text-xs font-medium text-orange-800">
                    backend
                  </span>
                </div>
                <div class="mt-4 grid grid-cols-[minmax(0,1fr)_5rem_minmax(0,1fr)_auto] gap-2">
                  <BaseInput
                    v-model.number="calcA"
                    name="calc-a"
                    autocomplete="off"
                    label="a"
                    type="number"
                    aria-label="first number"
                  />
                  <label class="flex min-w-0 flex-col gap-1">
                    <span class="sr-only">operation</span>
                    <select
                      v-model="calcOp"
                      name="calc-op"
                      :class="DEMO_SELECT"
                      aria-label="operation"
                    >
                      <option value="+">+</option>
                      <option value="-">−</option>
                      <option value="*">×</option>
                      <option value="/">÷</option>
                    </select>
                  </label>
                  <BaseInput
                    v-model.number="calcB"
                    name="calc-b"
                    autocomplete="off"
                    label="b"
                    type="number"
                    aria-label="second number"
                  />
                  <BaseButton
                    variant="primary"
                    :icon="false"
                    :loading="calculatorAction.loading.value"
                    @click="runCalculatorDemo"
                  >
                    run
                  </BaseButton>
                </div>
                <div
                  class="mt-4 space-y-2 rounded-xl border border-orange-200/50 bg-orange-50/30 p-3 text-sm"
                  role="status"
                  aria-live="polite"
                >
                  <p class="font-medium text-stone-700">request</p>
                  <p class="font-mono text-xs text-stone-600">POST /api/tools/calculator</p>
                  <p class="text-stone-900">
                    {{
                      calculatorAction.loading.value
                        ? "loading…"
                        : calculatorAction.lastError.value ??
                          (calculatorResult === null ? "No result yet." : `result: ${calculatorResult}`)
                    }}
                  </p>
                </div>
              </article>

              <article :class="DEMO_CARD">
                <div class="flex items-start justify-between gap-3">
                  <div>
                    <h4 class="text-base font-semibold text-stone-900">weather</h4>
                    <p class="mt-1 text-sm leading-6 text-stone-600">
                      GET lookup against the public weather endpoint.
                    </p>
                  </div>
                  <span class="rounded-full bg-orange-100 px-2.5 py-1 text-xs font-medium text-orange-800">
                    backend
                  </span>
                </div>
                <div class="mt-4 flex gap-2">
                  <BaseInput
                    v-model="weatherQuery"
                    class="flex-1"
                    name="weather-city"
                    autocomplete="off"
                    label="city"
                    aria-label="weather city"
                    placeholder="Wroclaw"
                  />
                  <BaseButton
                    variant="primary"
                    :icon="false"
                    :loading="weatherAction.loading.value"
                    @click="runWeatherDemo"
                  >
                    fetch
                  </BaseButton>
                </div>
                <div
                  class="mt-4 space-y-2 rounded-xl border border-orange-200/50 bg-orange-50/30 p-3 text-sm"
                  role="status"
                  aria-live="polite"
                >
                  <p class="font-medium text-stone-700">request</p>
                  <p class="font-mono text-xs text-stone-600">
                    GET /api{{ weatherLookupUrl(weatherQuery) }}
                  </p>
                  <p class="text-stone-900">
                    {{
                      weatherAction.loading.value
                        ? "loading…"
                        : weatherAction.lastError.value ?? weatherSummary
                    }}
                  </p>
                </div>
              </article>

              <article :class="DEMO_CARD">
                <div class="flex items-start justify-between gap-3">
                  <div>
                    <h4 class="text-base font-semibold text-stone-900">password API</h4>
                    <p class="mt-1 text-sm leading-6 text-stone-600">
                      POST to the public generator endpoint with the same defaults as the tool page.
                    </p>
                  </div>
                  <span class="rounded-full bg-orange-100 px-2.5 py-1 text-xs font-medium text-orange-800">
                    backend
                  </span>
                </div>
                <div class="mt-4 flex flex-wrap gap-3">
                  <BaseButton
                    variant="primary"
                    :icon="false"
                    :loading="passwordApiAction.loading.value"
                    @click="runPasswordApiDemo"
                  >
                    generate via API
                  </BaseButton>
                  <RouterLink to="/password-generator" :class="DEMO_LINK">
                    open full tool
                  </RouterLink>
                </div>
                <div
                  class="mt-4 space-y-2 rounded-xl border border-orange-200/50 bg-orange-50/30 p-3 text-sm"
                  role="status"
                  aria-live="polite"
                >
                  <p class="font-medium text-stone-700">request</p>
                  <p class="font-mono text-xs text-stone-600">POST /api/tools/password-generator</p>
                  <p class="break-all font-mono text-stone-900">
                    {{
                      passwordApiAction.loading.value
                        ? "loading…"
                        : passwordApiAction.lastError.value ?? (serverPassword || "No password yet.")
                    }}
                  </p>
                </div>
              </article>
            </div>
          </div>

          <div
            class="rounded-2xl border border-orange-200/50 bg-orange-50/40 p-4 text-sm leading-6 text-stone-600"
          >
            Production note: calculator and password generator already use public APIs today; this
            section exposes those same public routes in the Figma-style showcase.
          </div>
        </div>
      </section>

      <ToolsCatalogSection
        v-if="showUtilsSection"
        id="utils"
        label="utils"
        :count="utilsSectionCount"
        :open="isSectionOpen('utils')"
        @toggle="onSectionToggle('utils', $event)"
      >
        <nav aria-label="utils tools">
          <ul class="flex list-none flex-wrap justify-start gap-2.5 p-0">
            <li v-for="tab in utilsTabs" :key="tab.id">
              <RouterLink
                :to="tab.to"
                :class="tabPillClass()"
                @mouseenter="onPillIntent(tab)"
                @focus="onPillIntent(tab)"
              >
                <ToolIcon :slug="tab.id" class="size-3.5 shrink-0" />
                {{ tab.label }}
                <span v-if="publicTileBlurbForSlug(tab.id)" class="sr-only"
                  >— {{ publicTileBlurbForSlug(tab.id) }}</span
                >
              </RouterLink>
            </li>
          </ul>
        </nav>
      </ToolsCatalogSection>
      <ToolsCatalogSection
        v-for="section in tileSections"
        :id="section.category"
        :key="section.category"
        :label="section.label"
        :count="sectionCount(section)"
        :open="isSectionOpen(section.category)"
        @toggle="onSectionToggle(section.category, $event)"
      >
        <ToolTileGrid
          presentation="public"
          :sections="[section]"
          :show-category-headings="false"
          :section-ids="false"
          :resolve-route="toolRoute"
          :tile-chip="toolsPageChipForSlug"
        />
      </ToolsCatalogSection>
    </div>
  </PageShell>
</template>
