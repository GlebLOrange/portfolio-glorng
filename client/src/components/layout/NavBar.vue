<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import SiteLogo from "@/components/brand/SiteLogo.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import MenuIcon from "@/components/icons/MenuIcon.vue";
import MoonIcon from "@/components/icons/MoonIcon.vue";
import SunIcon from "@/components/icons/SunIcon.vue";
import NavMobileMenu from "@/components/layout/NavMobileMenu.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { useColorTheme } from "@/composables/useColorTheme";
import { useScrollDirection } from "@/composables/useScrollDirection";
import { iconActionClass } from "@/constants/httpStatusColors";
import { useAuthStore } from "@/stores/auth";
import { goHome } from "@/utils/goHome";
import { resolveNavSection } from "@/utils/navCurrent";
import { isResumeSurface } from "@/utils/publicSurface";

const headerEl = ref<HTMLElement | null>(null);
const menuToggleButton = ref<HTMLButtonElement | null>(null);
/* Reserve chrome height before ResizeObserver to reduce CLS */
const headerSpacerHeight = ref(72);
let resizeObserver: ResizeObserver | null = null;

const auth = useAuthStore();
const { preference: colorThemePreference, cyclePreference } = useColorTheme();
const router = useRouter();
const route = useRoute();
const mobileOpen = ref(false);
const navSection = computed(() => resolveNavSection(route.path));
const menuToggleClass = computed(() =>
  ["md:hidden self-center", iconActionClass("1xx", mobileOpen.value)].join(" "),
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
</script>

<template>
  <div>
    <div :style="{ height: `${headerSpacerHeight}px` }" aria-hidden="true" />

    <header
      id="site-header"
      ref="headerEl"
      class="fixed left-0 right-0 top-0 z-40 border-b border-surface-border bg-surface-card transition-transform duration-200 pt-[env(safe-area-inset-top)]"
      :class="isHeaderHidden ? '-translate-y-full pointer-events-none' : 'translate-y-0'"
      :inert="isHeaderInert"
    >
      <nav aria-label="main navigation">
        <div
          class="relative mx-auto flex max-w-5xl items-center justify-between gap-4 px-6 py-[15px]"
        >
          <RouterLink
            to="/"
            class="inline-flex min-h-11 shrink-0 items-center gap-2.5 text-surface-light"
            aria-label="Gleb.Y home"
            @click.prevent="handleGoHome"
          >
            <SiteLogo class-name="h-7 w-7 shrink-0" />
            <span class="text-base font-bold tracking-tight text-surface-light">Gleb.Y</span>
          </RouterLink>

          <div class="hidden md:flex nav-menu items-center text-sm shrink-0">
            <RouterLink
              to="/"
              class="nav-link-accent nav-item font-medium"
              :class="{
                'text-tertiary nav-current': navSection === 'portfolio',
              }"
              :aria-current="navSection === 'portfolio' ? 'page' : undefined"
              @click.prevent="handleGoHome"
            >
              Portfolio
            </RouterLink>

            <template v-if="!isResumeSurface">
              <RouterLink
                to="/tools"
                class="nav-link-quiet nav-item"
                :class="{ 'text-tertiary nav-current': navSection === 'tools' }"
                :aria-current="navSection === 'tools' ? 'page' : undefined"
              >
                Tools
              </RouterLink>

              <RouterLink
                to="/news"
                class="nav-link-quiet nav-item"
                :class="{ 'text-tertiary nav-current': navSection === 'news' }"
                :aria-current="navSection === 'news' ? 'page' : undefined"
              >
                News
              </RouterLink>

              <template v-if="auth.isAuthenticated">
                <span class="mx-1 h-4 w-px bg-surface-border" aria-hidden="true" />

                <RouterLink
                  to="/admin"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-tertiary nav-current': navSection === 'admin' }"
                  :aria-current="navSection === 'admin' ? 'page' : undefined"
                >
                  Admin
                </RouterLink>

                <RouterLink
                  to="/settings"
                  class="nav-link-quiet nav-item"
                  :class="{ 'text-tertiary nav-current': navSection === 'settings' }"
                  :aria-current="navSection === 'settings' ? 'page' : undefined"
                >
                  Settings
                </RouterLink>
              </template>
            </template>
          </div>

          <div class="hidden md:flex items-center gap-2 shrink-0">
            <RouterLink
              to="/#contacts"
              class="nav-item border border-surface-border bg-surface-dark px-3 text-sm font-medium text-surface-light transition-colors hover:border-tertiary hover:text-tertiary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
            >
              Contact
            </RouterLink>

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

          <div class="flex md:hidden items-center gap-2">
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
