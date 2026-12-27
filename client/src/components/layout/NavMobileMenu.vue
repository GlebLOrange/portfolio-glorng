<script setup lang="ts">
import { computed, nextTick, onUnmounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import CopyIcon from "@/components/icons/CopyIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import { useClipboard } from "@/composables/useClipboard";
import { useNotify } from "@/composables/useNotify";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import { useResumeCvActions } from "@/composables/useResumeCvActions";
import { useScrollLock } from "@/composables/useScrollLock";
import { PORTFOLIO_SECTION_LINKS } from "@/constants/portfolioSections";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { useAuthStore } from "@/stores/auth";
import { resolveNavSection } from "@/utils/navCurrent";
import { isConstrainedSurface, isManagedSurface } from "@/utils/publicSurface";

const props = defineProps<{
  open: boolean;
}>();

const emit = defineEmits<{ close: []; "go-home": [] }>();

const auth = useAuthStore();
const { toast } = useNotify();
const portfolioTools = usePortfolioTools();
const route = useRoute();
const router = useRouter();
const menuRoot = ref<HTMLElement | null>(null);
const { copy } = useClipboard();
const { downloadCv, isDownloadingCv } = useResumeCvActions();
const contactEmail = RESUME_FALLBACK.links.email?.trim() ?? "";

const navSection = computed(() => resolveNavSection(route.path));
const showToolsNav = computed(() => !isConstrainedSurface || portfolioTools.hasEnabledTools.value);
const showNewsNav = computed(() => !isConstrainedSurface || portfolioTools.isToolEnabled("news"));
const showAdminNav = computed(() => !isConstrainedSurface);
const showSettingsNav = computed(() => !isConstrainedSurface || isManagedSurface);
const showLoginNav = computed(
  () => !isConstrainedSurface || (isManagedSurface && portfolioTools.hasAuthGatedTools.value),
);
const isPortfolio = computed(
  () =>
    navSection.value === "portfolio" ||
    route.path === "/profile" ||
    route.path.startsWith("/profile/"),
);

useScrollLock(() => props.open);

function focusableElements(): HTMLElement[] {
  const root = menuRoot.value;
  if (!root) return [];
  return Array.from(
    root.querySelectorAll<HTMLElement>(
      'a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])',
    ),
  );
}

function trapFocus(event: KeyboardEvent): void {
  const focusable = focusableElements();
  const first = focusable[0];
  const last = focusable.at(-1);
  if (!first || !last) return;

  if (event.shiftKey && document.activeElement === first) {
    event.preventDefault();
    last.focus();
    return;
  }
  if (!event.shiftKey && document.activeElement === last) {
    event.preventDefault();
    first.focus();
  }
}

function onKeydown(event: KeyboardEvent): void {
  if (event.key === "Escape") {
    emit("close");
    return;
  }
  if (event.key === "Tab" && props.open) trapFocus(event);
}

function handleSectionClick(): void {
  emit("close");
}

function handleLogout(): void {
  auth.logout();
  toast("Signed out", "info");
  emit("close");
  void router.push("/");
}

async function copyEmail(): Promise<void> {
  if (!contactEmail) return;
  await copy(contactEmail);
  emit("close");
}

async function handleDownloadCv(): Promise<void> {
  await downloadCv();
  emit("close");
}

watch(
  () => route.fullPath,
  () => emit("close"),
);

watch(
  () => props.open,
  async (open) => {
    if (!open) {
      document.removeEventListener("keydown", onKeydown);
      return;
    }
    document.addEventListener("keydown", onKeydown);
    await nextTick();
    focusableElements()[0]?.focus();
  },
  { immediate: true },
);

onUnmounted(() => document.removeEventListener("keydown", onKeydown));
</script>

<template>
  <div
    v-if="open"
    id="nav-mobile-menu"
    ref="menuRoot"
    class="md:hidden border-t border-surface-border bg-surface-card"
  >
    <div class="site-header-shell mx-auto flex w-full flex-col nav-menu px-6 py-4">
      <RouterLink
        to="/"
        class="nav-link-accent nav-item text-base font-medium hover:bg-surface-grid"
        :class="{ 'text-surface-light nav-current': navSection === 'portfolio' }"
        :aria-current="navSection === 'portfolio' ? 'page' : undefined"
        @click.prevent="emit('go-home')"
      >
        portfolio
      </RouterLink>

      <RouterLink
        v-if="showNewsNav"
        to="/news"
        class="nav-link-quiet nav-item text-base hover:bg-surface-grid"
        :class="{ 'text-surface-light nav-current': navSection === 'news' }"
        :aria-current="navSection === 'news' ? 'page' : undefined"
        @click="emit('close')"
      >
        news
      </RouterLink>

      <RouterLink
        v-if="showToolsNav"
        to="/tools"
        class="nav-link-quiet nav-item text-base hover:bg-surface-grid"
        :class="{ 'text-surface-light nav-current': navSection === 'tools' }"
        :aria-current="navSection === 'tools' ? 'page' : undefined"
        @click="emit('close')"
      >
        tools
      </RouterLink>

      <RouterLink
        v-if="showLoginNav && !auth.isAuthenticated"
        to="/login"
        class="nav-link-quiet nav-item text-base hover:bg-surface-grid"
        :class="{ 'text-surface-light nav-current': navSection === 'login' }"
        :aria-current="navSection === 'login' ? 'page' : undefined"
        @click="emit('close')"
      >
        login
      </RouterLink>

      <template v-if="isPortfolio">
        <div class="border-t border-surface-border my-2" />
        <p class="text-label text-surface-mid px-2 py-1 mb-1">On this page</p>
        <a
          v-for="link in PORTFOLIO_SECTION_LINKS"
          :key="link.href"
          :href="link.href"
          class="nav-link nav-item text-base hover:bg-surface-card"
          @click="handleSectionClick"
        >
          {{ link.label }}
        </a>
      </template>

      <div class="border-t border-surface-border my-2" />
      <button
        v-if="contactEmail"
        type="button"
        class="nav-link-quiet nav-item text-base hover:bg-surface-grid text-left"
        @click="copyEmail"
      >
        <CopyIcon class-name="size-4 shrink-0" />
        copy email
      </button>
      <button
        type="button"
        class="nav-link-quiet nav-item text-base hover:bg-surface-grid text-left"
        :disabled="isDownloadingCv"
        @click="handleDownloadCv"
      >
        <DownloadIcon class-name="size-4 shrink-0" />
        {{ isDownloadingCv ? "downloading…" : "download cv" }}
      </button>

      <template v-if="showSettingsNav && auth.isAuthenticated">
        <div class="border-t border-surface-border my-2" />

        <RouterLink
          v-if="showAdminNav"
          to="/admin"
          class="nav-link-quiet nav-item text-base hover:bg-surface-grid"
          :class="{ 'text-surface-light nav-current': navSection === 'admin' }"
          :aria-current="navSection === 'admin' ? 'page' : undefined"
          @click="emit('close')"
        >
          admin
        </RouterLink>

        <RouterLink
          to="/settings"
          class="nav-link-quiet nav-item text-base hover:bg-surface-grid"
          :class="{ 'text-surface-light nav-current': navSection === 'settings' }"
          :aria-current="navSection === 'settings' ? 'page' : undefined"
          @click="emit('close')"
        >
          settings
        </RouterLink>

        <button
          type="button"
          class="nav-link-quiet text-status-error nav-item text-base hover:bg-surface-grid text-left"
          @click="handleLogout"
        >
          <CloseIcon class-name="size-4 shrink-0" />
          logout
        </button>
      </template>
    </div>
  </div>
</template>
