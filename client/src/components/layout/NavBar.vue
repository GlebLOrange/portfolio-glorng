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
    return "color theme: light. click for dark.";
  }
  return "color theme: dark. click for light.";
});

// Hide on scroll everywhere except while the mobile menu is open so fixed chrome
// cannot steal taps on hero CTAs (esp. ~375px portfolio after scroll).
const { isHidden: isHeaderHidden, show: showHeader } = useScrollDirection({
  // Keep brand + nav pinned on sparse 404 so orientation never scrolls away.
  disabled: () => mobileOpen.value || route.name === "not-found",
});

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
    >
      <nav aria-label="main navigation">
        <div
          class="relative mx-auto flex max-w-5xl items-center justify-between gap-4 px-6 py-[15px]"
        >
          <RouterLink
            to="/"
            class="inline-flex min-h-11 min-w-11 items-center justify-center text-tertiary"
            aria-label="gleb.y home"
            @click.prevent="handleGoHome"
          >
            <SiteLogo class-name="h-9 w-auto" />
          </RouterLink>

          <div class="hidden md:flex nav-menu items-center text-base shrink-0">
            <RouterLink
              to="/"
              class="nav-link-accent nav-item font-medium"
              :class="{
                'text-accent-coral nav-current': navSection === 'portfolio',
              }"
              :aria-current="navSection === 'portfolio' ? 'page' : undefined"
              @click.prevent="handleGoHome"
            >
              portfolio
            </RouterLink>

            <template v-if="!isResumeSurface">
              <span class="mx-1 h-4 w-px bg-surface-border" aria-hidden="true" />

              <RouterLink
                to="/news"
                class="nav-link-quiet nav-item"
                :class="{ 'text-accent-coral nav-current': navSection === 'news' }"
                :aria-current="navSection === 'news' ? 'page' : undefined"
              >
                news
              </RouterLink>

              <RouterLink
                to="/tools"
                class="nav-link-quiet nav-item"
                :class="{ 'text-accent-coral nav-current': navSection === 'tools' }"
                :aria-current="navSection === 'tools' ? 'page' : undefined"
              >
                tools
              </RouterLink>

              <RouterLink
                v-if="!auth.isAuthenticated"
                to="/login"
                class="nav-link-quiet nav-item"
                :class="{ 'text-accent-coral nav-current': navSection === 'login' }"
                :aria-current="navSection === 'login' ? 'page' : undefined"
              >
                login
              </RouterLink>

              <RouterLink
                v-if="auth.isAuthenticated"
                to="/settings"
                class="nav-link-quiet nav-item"
                :class="{
                  'text-accent-coral nav-current': navSection === 'settings',
                }"
                :aria-current="navSection === 'settings' ? 'page' : undefined"
              >
                settings
              </RouterLink>

              <button
                v-if="auth.isAuthenticated"
                type="button"
                class="nav-link-quiet text-status-error nav-item"
                @click="handleLogout"
              >
                <CloseIcon class-name="size-4 shrink-0" />
                logout
              </button>
            </template>
          </div>

          <IconActionButton
            quiet
            class="shell-outside-end top-1/2 hidden -translate-y-1/2 md:inline-flex"
            :aria-label="themeToggleLabel"
            :title="themeToggleLabel"
            @click="cyclePreference()"
          >
            <!-- sun = light, moon = dark -->
            <SunIcon v-if="colorThemePreference === 'light'" class-name="size-4" />
            <MoonIcon v-else class-name="size-4" />
          </IconActionButton>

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
