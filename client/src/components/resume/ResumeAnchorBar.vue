<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from "vue";

import type { PortfolioSectionLink } from "@/constants/portfolioSections";

const props = defineProps<{
  links: PortfolioSectionLink[];
}>();

const activeHref = ref<string>(props.links[0]?.href ?? "");
let observer: IntersectionObserver | null = null;

function setupObserver(): void {
  observer?.disconnect();
  observer = null;
  if (typeof window === "undefined" || typeof IntersectionObserver === "undefined") {
    return;
  }

  const sections = props.links
    .map((link) => {
      const id = link.href.replace(/^#/, "");
      return document.getElementById(id);
    })
    .filter((el): el is HTMLElement => el !== null);

  if (!sections.length) return;

  observer = new IntersectionObserver(
    (entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      const top = visible[0];
      if (top?.target.id) {
        activeHref.value = `#${top.target.id}`;
      }
    },
    { rootMargin: "-20% 0px -65% 0px", threshold: 0 },
  );

  for (const section of sections) {
    observer.observe(section);
  }
}

function handleClick(href: string): void {
  activeHref.value = href;
}

onMounted(setupObserver);
watch(() => props.links.map((l) => l.href).join(","), setupObserver);
onBeforeUnmount(() => {
  observer?.disconnect();
  observer = null;
});
</script>

<template>
  <nav
    aria-label="portfolio sections"
    class="border-y border-surface-border overflow-x-auto print:hidden md:hidden"
  >
    <ul class="m-0 flex min-w-max list-none items-center gap-1 p-0">
      <li v-for="link in links" :key="link.href">
        <a
          :href="link.href"
          class="inline-flex min-h-11 items-center border-b-2 px-3.5 text-sm font-medium whitespace-nowrap transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50 rounded-t"
          :class="
            activeHref === link.href
              ? 'border-tertiary text-surface-light'
              : 'border-transparent text-surface-muted hover:text-surface-light'
          "
          :aria-current="activeHref === link.href ? 'location' : undefined"
          @click="handleClick(link.href)"
        >
          {{ link.label }}
        </a>
      </li>
    </ul>
  </nav>
</template>
