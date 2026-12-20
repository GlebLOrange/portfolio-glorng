<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import SiteLogo from "@/components/brand/SiteLogo.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import CopyIcon from "@/components/icons/CopyIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import MenuIcon from "@/components/icons/MenuIcon.vue";
import MoonIcon from "@/components/icons/MoonIcon.vue";
import SunIcon from "@/components/icons/SunIcon.vue";
import NavMobileMenu from "@/components/layout/NavMobileMenu.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { useClipboard } from "@/composables/useClipboard";
import { useColorTheme } from "@/composables/useColorTheme";
import { useResumeCvActions } from "@/composables/useResumeCvActions";
import { useScrollDirection } from "@/composables/useScrollDirection";
import { iconActionClass } from "@/constants/httpStatusColors";
import { PORTFOLIO_SECTION_LINKS } from "@/constants/portfolioSections";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { useAuthStore } from "@/stores/auth";
import { goHome } from "@/utils/goHome";
import { resolveNavSection } from "@/utils/navCurrent";
import { isResumeSurface } from "@/utils/publicSurface";

const headerEl = ref<HTMLElement | null>(null);
const menuToggleButton = ref<HTMLButtonElement | null>(null);
/* Reserve chrome height before ResizeObserver to reduce CLS */
const headerSpacerHeight = ref(112);
let resizeObserver: ResizeObserver | null = null;

const auth = useAuthStore();
const { preference: colorThemePreference, cyclePreference } = useColorTheme();
const { copy } = useClipboard();
const { downloadCv, isDownloadingCv } = useResumeCvActions();
const router = useRouter();
const route = useRoute();
const mobileOpen = ref(false);
const navSection = computed(() => resolveNavSection(route.path));
const isPortfolio = computed(
  () =>
    navSection.value === "portfolio" ||
    route.path === "/profile" ||
    route.path.startsWith("/profile/"),
);
const menuToggleClass = computed(() =>
  ["md:hidden self-center", iconActionClass("1xx", mobileOpen.value, { neutral: true })].join(" "),
);
const contactEmail = RESUME_FALLBACK.links.email?.trim() ?? "";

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

function setPageInert(open: boolean): void {
  const main = document.getElementById("main-content");
  const footer = document.querySelector("footer");
  if (open) {
    main?.setAttribute("inert", "");
    footer?.setAttribute("inert", "");
  } else {
    main?.removeAttribute("inert");
    footer?.removeAttribute("inert");
  }
}

watch(mobileOpen, async (open) => {
  if (open) {
    showHeader();
  } else {
    await nextTick();
    menuToggleButton.value?.focus();
  }
  setPageInert(open);
});

onMounted(() => {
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
  setPageInert(false);
});

function handleLogout(): void {
  auth.logout();
  void router.push("/");
}

function toggleMobileMenu(): void {
  mobileOpen.value = !mobileOpen.value;
}

function closeMobileMenu(): void {
  mobileOpen.value = false;
}

async function handleGoHome(): Promise<void> {
  closeMobileMenu();
  showHeader();
  await goHome(router);
}

async function copyEmail(): Promise<void> {
  if (!contactEmail) return;
  await copy(contactEmail);
}
</script>

<template>
  <div>
    <div :style="{ height: `${headerSpacerHeight}px` }" aria-hidden="true" />

    <header
      id="site-header"
      ref="headerEl"
      class="fixed left-0 right-0 top-0 z-40 border-b border-surface-border bg-page/80 backdrop-blur-md transition-transform duration-200 pt-[env(safe-area-inset-top)]"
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
                Portfolio
              </RouterLink>

              <template v-if="!isResumeSurface">
                <RouterLink
                  to="/news"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-surface-light nav-current': navSection === 'news' }"
                  :aria-current="navSection === 'news' ? 'page' : undefined"
                >
                  News
                </RouterLink>

                <RouterLink
                  to="/tools"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-surface-light nav-current': navSection === 'tools' }"
                  :aria-current="navSection === 'tools' ? 'page' : undefined"
                >
                  Tools
                </RouterLink>

                <RouterLink
                  v-if="!auth.isAuthenticated"
                  to="/login"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-surface-light nav-current': navSection === 'login' }"
                  :aria-current="navSection === 'login' ? 'page' : undefined"
                >
                  Login
                </RouterLink>

                <template v-if="auth.isAuthenticated">
                  <span class="mx-1 h-4 w-px bg-surface-border" aria-hidden="true" />

                  <RouterLink
                    to="/admin"
                    class="nav-link-quiet nav-item"
                    :class="{ 'text-surface-light nav-current': navSection === 'admin' }"
                    :aria-current="navSection === 'admin' ? 'page' : undefined"
                  >
                    Admin
                  </RouterLink>

                  <RouterLink
                    to="/settings"
                    class="nav-link-quiet nav-item"
                    :class="{ 'text-surface-light nav-current': navSection === 'settings' }"
                    :aria-current="navSection === 'settings' ? 'page' : undefined"
                  >
                    Settings
                  </RouterLink>
                </template>
              </template>
            </div>

            <div class="flex items-center gap-2 shrink-0">
              <button
                v-if="contactEmail"
                type="button"
                class="hidden min-h-11 items-center gap-1.5 rounded-lg border border-surface-border bg-surface-card px-3.5 text-xs font-medium text-surface-light transition-colors hover:bg-surface-grid focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral lg:inline-flex"
                @click="copyEmail"
              >
                <CopyIcon class-name="size-3.5 shrink-0 text-surface-muted" />
                Copy email
              </button>
              <button
                type="button"
                class="inline-flex min-h-11 items-center gap-1.5 rounded-lg bg-primary px-4 text-xs font-medium text-on-primary transition-colors hover:brightness-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral disabled:opacity-50"
                :disabled="isDownloadingCv"
                @click="downloadCv"
              >
                <DownloadIcon class-name="size-3.5 shrink-0" />
                {{ isDownloadingCv ? "Downloading…" : "Download CV" }}
              </button>

              <button
                v-if="auth.isAuthenticated"
                type="button"
                class="nav-link-quiet text-status-error nav-item"
                @click="handleLogout"
              >
                <CloseIcon class-name="size-4 shrink-0" />
                Logout
              </button>

              <IconActionButton
                quiet
                :aria-label="themeToggleLabel"
                :title="themeToggleLabel"
                @click="cyclePreference()"
              >
                <!-- sun = light, moon = dark -->
                <SunIcon v-if="colorThemePreference === 'light'" class-name="size-4" />
                <MoonIcon v-else class-name="size-4" />
              </IconActionButton>
            </div>
          </div>

          <div class="flex md:hidden items-center gap-2">
            <button
              type="button"
              class="inline-flex min-h-11 items-center gap-1.5 rounded-lg bg-primary px-3 text-xs font-medium text-on-primary"
              :disabled="isDownloadingCv"
              aria-label="Download CV"
              @click="downloadCv"
            >
              <DownloadIcon class-name="size-3.5 shrink-0" />
              CV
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

        <nav
          v-if="isPortfolio"
          aria-label="portfolio sections"
          class="site-header-shell mx-auto hidden w-full justify-center overflow-x-auto px-6 pb-3 md:flex print:hidden"
        >
          <ul
            class="m-0 flex min-w-max list-none items-center gap-1 rounded-full border border-surface-border bg-surface-card p-1"
          >
            <li v-for="link in PORTFOLIO_SECTION_LINKS" :key="link.href">
              <a
                :href="link.href"
                class="inline-flex min-h-9 items-center rounded-full px-3.5 py-1.5 text-sm font-medium text-surface-muted transition-colors hover:bg-page hover:text-surface-light focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
              >
                {{ link.label }}
              </a>
            </li>
          </ul>
        </nav>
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
