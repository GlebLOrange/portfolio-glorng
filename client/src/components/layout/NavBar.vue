<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import SiteLogo from "@/components/brand/SiteLogo.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import MenuIcon from "@/components/icons/MenuIcon.vue";
import MoonIcon from "@/components/icons/MoonIcon.vue";
import SunIcon from "@/components/icons/SunIcon.vue";
import NavMobileMenu from "@/components/layout/NavMobileMenu.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { useColorTheme } from "@/composables/useColorTheme";
import { useNotify } from "@/composables/useNotify";
import { acquireInert, releaseInert } from "@/composables/useOverlayShell";
import { usePortfolioTools } from "@/composables/usePortfolioTools";
import { useResumeCvActions } from "@/composables/useResumeCvActions";
import { useScrollDirection } from "@/composables/useScrollDirection";
import { iconActionClass } from "@/constants/httpStatusColors";
import { useAuthStore } from "@/stores/auth";
import { goHome } from "@/utils/goHome";
import { resolveNavSection } from "@/utils/navCurrent";
import { isConstrainedSurface, isManagedSurface } from "@/utils/publicSurface";

const headerEl = ref<HTMLElement | null>(null);
const menuToggleButton = ref<HTMLButtonElement | null>(null);
/* Reserve chrome height before ResizeObserver to reduce CLS */
const headerSpacerHeight = ref(78);
let resizeObserver: ResizeObserver | null = null;

const auth = useAuthStore();
const { toast } = useNotify();
const portfolioTools = usePortfolioTools();
const { preference: colorThemePreference, cyclePreference } = useColorTheme();
const { downloadCv, isDownloadingCv } = useResumeCvActions();
const router = useRouter();
const route = useRoute();
const mobileOpen = ref(false);
const navSection = computed(() => resolveNavSection(route.path));
const showToolsNav = computed(() => !isConstrainedSurface || portfolioTools.hasEnabledTools.value);
const showNewsNav = computed(() => !isConstrainedSurface || portfolioTools.isToolEnabled("news"));
const showAdminNav = computed(() => !isConstrainedSurface);
const showSettingsNav = computed(() => !isConstrainedSurface || isManagedSurface);
const menuToggleClass = computed(() =>
  ["md:hidden self-center", iconActionClass("1xx", mobileOpen.value, { neutral: true })].join(" "),
);

const themeToggleLabel = computed(() => {
  if (colorThemePreference.value === "light") {
    return "Color theme: light. Click for dark.";
  }
  return "Color theme: dark. Click for light.";
});

// Hide on scroll everywhere except while the mobile menu is open or a route opts out.
const { isHidden: isHeaderHidden, show: showHeader } = useScrollDirection({
  disabled: () => mobileOpen.value || route.meta.hideHeaderOnScroll === false,
});
const isHeaderInert = computed(() => isHeaderHidden.value);

let heldInertRoots: HTMLElement[] = [];
let closeReason: "dismiss" | "navigate" = "dismiss";

function syncPageInert(open: boolean): void {
  if (open) {
    if (heldInertRoots.length === 0) {
      heldInertRoots = acquireInert([
        document.getElementById("main-content"),
        document.querySelector("footer"),
      ]);
    }
    return;
  }
  if (heldInertRoots.length > 0) {
    releaseInert(heldInertRoots);
    heldInertRoots = [];
  }
}

watch(
  () => route.fullPath,
  () => {
    if (mobileOpen.value) {
      closeReason = "navigate";
      mobileOpen.value = false;
    }
  },
);

watch(mobileOpen, async (open) => {
  if (open) {
    showHeader();
    syncPageInert(true);
    return;
  }
  const shouldRestoreFocus = closeReason === "dismiss";
  closeReason = "dismiss";
  syncPageInert(false);
  if (shouldRestoreFocus) {
    await nextTick();
    menuToggleButton.value?.focus();
  }
});

onMounted(() => {
  if (isManagedSurface) {
    void portfolioTools.load();
  }
  if (typeof ResizeObserver !== "undefined") {
    resizeObserver = new ResizeObserver(() => {
      headerSpacerHeight.value = headerEl.value?.offsetHeight ?? 0;
    });
    if (headerEl.value) resizeObserver.observe(headerEl.value);
  } else {
    headerSpacerHeight.value = headerEl.value?.offsetHeight ?? 0;
  }
});

onBeforeUnmount(() => {
  resizeObserver?.disconnect();
  resizeObserver = null;
  syncPageInert(false);
});

function handleLogout(): void {
  auth.logout();
  toast("Signed out", "info");
  void router.push("/");
}

function toggleMobileMenu(): void {
  mobileOpen.value = !mobileOpen.value;
}

function closeMobileMenu(): void {
  mobileOpen.value = false;
}

async function handleGoHome(): Promise<void> {
  closeReason = "navigate";
  closeMobileMenu();
  showHeader();
  await goHome(router);
}
</script>

<template>
  <div>
    <div :style="{ height: `${headerSpacerHeight}px` }" aria-hidden="true" />

    <header
      id="site-header"
      ref="headerEl"
      class="fixed left-0 right-0 top-0 z-40 border-b border-outline-variant bg-page/80 backdrop-blur-md transition-transform duration-200 pt-[env(safe-area-inset-top)]"
      :class="isHeaderHidden ? '-translate-y-full pointer-events-none' : 'translate-y-0'"
      :inert="isHeaderInert"
    >
      <nav aria-label="main navigation">
        <div
          class="site-header-shell relative mx-auto flex w-full items-center justify-between gap-3 px-6 py-3"
        >
          <RouterLink
            to="/"
            class="inline-flex min-h-11 shrink-0 items-center gap-2.5 text-surface-light"
            aria-label="Gleb.Y home"
            @click.prevent="handleGoHome"
          >
            <SiteLogo class-name="h-8 w-8 shrink-0" />
            <span class="text-base font-semibold tracking-tight text-surface-light"
              >Gleb<span class="text-surface-muted">.Y</span></span
            >
          </RouterLink>

          <div class="ml-auto hidden shrink-0 items-center gap-3 md:flex">
            <div class="nav-menu flex shrink-0 items-center text-sm">
              <RouterLink
                to="/"
                class="nav-link-accent nav-item font-medium"
                :class="{
                  'text-surface-light nav-current': navSection === 'portfolio',
                }"
                :aria-current="navSection === 'portfolio' ? 'page' : undefined"
                @click.prevent="handleGoHome"
              >
                portfolio
              </RouterLink>

              <RouterLink
                v-if="showNewsNav"
                to="/news"
                class="nav-link-quiet nav-item"
                :class="{ 'text-surface-light nav-current': navSection === 'news' }"
                :aria-current="navSection === 'news' ? 'page' : undefined"
              >
                news
              </RouterLink>

              <RouterLink
                v-if="showToolsNav"
                to="/tools"
                class="nav-link-quiet nav-item"
                :class="{ 'text-surface-light nav-current': navSection === 'tools' }"
                :aria-current="navSection === 'tools' ? 'page' : undefined"
              >
                tools
              </RouterLink>

              <template v-if="showSettingsNav && auth.isAuthenticated">
                <span class="mx-1 h-4 w-px bg-surface-border" aria-hidden="true" />

                <RouterLink
                  v-if="showAdminNav"
                  to="/admin"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-surface-light nav-current': navSection === 'admin' }"
                  :aria-current="navSection === 'admin' ? 'page' : undefined"
                >
                  admin
                </RouterLink>

                <RouterLink
                  to="/settings"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-surface-light nav-current': navSection === 'settings' }"
                  :aria-current="navSection === 'settings' ? 'page' : undefined"
                >
                  settings
                </RouterLink>
              </template>
            </div>

            <div class="flex items-center gap-2 shrink-0">
              <button
                v-if="auth.isAuthenticated"
                type="button"
                class="nav-link-quiet text-status-error nav-item"
                @click="handleLogout"
              >
                <CloseIcon class-name="size-4 shrink-0" />
                logout
              </button>

              <!-- Wide screens park this on the header’s right edge, outside the shell. -->
              <IconActionButton
                quiet
                class="action-rail-header-out hidden md:inline-flex"
                :aria-label="themeToggleLabel"
                :title="themeToggleLabel"
                @click="cyclePreference()"
              >
                <SunIcon v-if="colorThemePreference === 'light'" class-name="size-4" />
                <MoonIcon v-else class-name="size-4" />
              </IconActionButton>
            </div>
          </div>

          <div class="flex md:hidden items-center gap-2">
            <button
              type="button"
              class="inline-flex min-h-11 items-center gap-1.5 rounded-full bg-primary px-3.5 text-xs font-medium text-on-primary"
              :disabled="isDownloadingCv"
              aria-label="download cv"
              @click="downloadCv"
            >
              <DownloadIcon class-name="size-3.5 shrink-0" />
              cv
            </button>
            <IconActionButton
              quiet
              :aria-label="themeToggleLabel"
              :title="themeToggleLabel"
              @click="cyclePreference()"
            >
              <SunIcon v-if="colorThemePreference === 'light'" class-name="size-4" />
              <MoonIcon v-else class-name="size-4" />
            </IconActionButton>
            <button
              ref="menuToggleButton"
              type="button"
              :class="menuToggleClass"
              :aria-expanded="mobileOpen"
              aria-controls="nav-mobile-menu"
              aria-label="toggle navigation menu"
              @click="toggleMobileMenu"
            >
              <MenuIcon :open="mobileOpen" class-name="size-4" />
            </button>
          </div>
        </div>
      </nav>

      <NavMobileMenu :open="mobileOpen" @close="closeMobileMenu" @go-home="handleGoHome" />
    </header>

    <div
      v-if="mobileOpen"
      class="fixed inset-0 z-30 bg-surface-dark/50 md:hidden"
      aria-hidden="true"
      @click="closeMobileMenu"
    />
  </div>
</template>
