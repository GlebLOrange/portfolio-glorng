<script setup lang="ts">
import { ref } from "vue";
import { RouterLink } from "vue-router";

import ExternalLinkIcon from "@/components/icons/ExternalLinkIcon.vue";
import CaseStudyDiagram from "@/components/resume/diagrams/CaseStudyDiagram.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseModal from "@/components/ui/BaseModal.vue";
import Spoiler from "@/components/ui/Spoiler.vue";
import { PORTFOLIO_CV_CHIP_CLASS } from "@/constants/portfolioSections";
import type { Project } from "@/types";
import { isExternalHref, safeNavigationHref } from "@/utils/safeUrl";

withDefaults(
  defineProps<{
    projects: Project[];
    layout?: "grid" | "stack";
  }>(),
  {
    layout: "grid",
  },
);

const selected = ref<Project | null>(null);

function safeProjectHref(url: string): string | null {
  return safeNavigationHref(url);
}

function isExternal(url: string): boolean {
  const safe = safeProjectHref(url);
  return Boolean(safe && isExternalHref(safe));
}

const REPO_HOST_SUFFIXES = ["github.com", "gitlab.com", "codeberg.org"] as const;

function isRepoHost(hostname: string): boolean {
  const host = hostname.toLowerCase();
  return REPO_HOST_SUFFIXES.some((suffix) => host === suffix || host.endsWith(`.${suffix}`));
}

function linkLabel(url: string): string {
  try {
    const parsed = new URL(url, "https://example.invalid");
    if (isRepoHost(parsed.hostname)) {
      return "repository";
    }
    const path = parsed.pathname.toLowerCase();
    if (path.includes("/reference/security") || path.endsWith("security.html")) {
      return "security docs";
    }
  } catch {
    // relative or non-URL path — fall through
  }
  return isExternal(url) ? "Live site" : "Open";
}

function openProject(project: Project): void {
  selected.value = project;
}

function closeProject(): void {
  selected.value = null;
}
</script>

<template>
  <div
    class="case-study-list grid grid-cols-1 gap-4"
    :class="layout === 'grid' ? 'md:grid-cols-2' : ''"
  >
    <article
      v-for="proj in projects"
      :key="proj.slug"
      role="button"
      class="bento-card cv-print-entry min-w-0 cursor-pointer overflow-hidden"
      tabindex="0"
      @click="openProject(proj)"
      @keydown.enter.self="openProject(proj)"
      @keydown.space.self.prevent="openProject(proj)"
    >
      <CaseStudyDiagram :project="proj" />

      <div class="flex flex-col gap-3 p-4 sm:p-5">
        <div class="flex items-start justify-between gap-3">
          <h3 class="card-title text-balance font-mono">{{ proj.name }}</h3>
          <button
            type="button"
            class="inline-flex size-11 shrink-0 items-center justify-center rounded-full border border-transparent text-surface-muted transition-colors hover:border-surface-light hover:text-surface-light focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral print:hidden"
            :aria-label="`Inspect ${proj.name}`"
            @click.stop="openProject(proj)"
          >
            <span aria-hidden="true">↗</span>
          </button>
        </div>
        <p class="text-body text-pretty">{{ proj.description }}</p>

        <div v-if="proj.result" class="text-sm">
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-surface-muted">
            Result
          </p>
          <p class="mt-0.5 text-sm leading-relaxed text-surface-light">{{ proj.result }}</p>
        </div>

        <Spoiler v-if="proj.problem || proj.approach" label="problem & approach" @click.stop>
          <dl class="mt-3 space-y-2 border-t border-surface-border pt-3">
            <div v-if="proj.problem">
              <dt class="text-label text-surface-muted">problem</dt>
              <dd class="text-body mt-0.5">{{ proj.problem }}</dd>
            </div>
            <div v-if="proj.approach">
              <dt class="text-label text-surface-muted">approach</dt>
              <dd class="text-body mt-0.5">{{ proj.approach }}</dd>
            </div>
          </dl>
        </Spoiler>

        <div class="flex flex-wrap gap-1.5">
          <span v-for="t in proj.tech" :key="t" :class="[PORTFOLIO_CV_CHIP_CLASS, 'text-xs']">
            {{ t }}
          </span>
        </div>

        <p v-if="proj.url && safeProjectHref(proj.url)" class="mt-0.5" @click.stop>
          <a
            v-if="isExternal(proj.url)"
            :href="safeProjectHref(proj.url) ?? undefined"
            target="_blank"
            rel="noopener noreferrer"
            class="text-link inline-flex min-h-6 items-center gap-0.5 text-xs font-medium leading-none"
          >
            {{ linkLabel(proj.url) }}
            <ExternalLinkIcon class-name="size-3 shrink-0" />
            <span class="sr-only">(opens in new tab)</span>
          </a>
          <RouterLink
            v-else
            :to="safeProjectHref(proj.url)!"
            class="text-link inline-flex min-h-6 items-center gap-0.5 text-xs font-medium leading-none"
          >
            {{ linkLabel(proj.url) }}
          </RouterLink>
        </p>
      </div>
    </article>
  </div>

  <BaseModal
    :open="selected !== null"
    :title="selected?.name ?? 'Project'"
    max-width="lg"
    @close="closeProject"
  >
    <div v-if="selected" class="space-y-5">
      <CaseStudyDiagram :project="selected" />
      <p class="text-sm leading-relaxed text-surface-muted">{{ selected.description }}</p>
      <dl class="space-y-3">
        <div v-if="selected.problem">
          <dt class="font-mono text-xs font-semibold uppercase tracking-wider text-surface-light">
            Problem
          </dt>
          <dd class="mt-1 text-sm text-surface-sage">{{ selected.problem }}</dd>
        </div>
        <div v-if="selected.approach">
          <dt class="font-mono text-xs font-semibold uppercase tracking-wider text-surface-light">
            Approach
          </dt>
          <dd class="mt-1 text-sm text-surface-sage">{{ selected.approach }}</dd>
        </div>
        <div v-if="selected.result">
          <dt class="font-mono text-xs font-semibold uppercase tracking-wider text-surface-light">
            Result
          </dt>
          <dd class="mt-1 text-sm text-surface-sage">{{ selected.result }}</dd>
        </div>
      </dl>
      <div class="flex flex-wrap gap-1.5">
        <span v-for="t in selected.tech" :key="t" :class="[PORTFOLIO_CV_CHIP_CLASS, 'text-xs']">
          {{ t }}
        </span>
      </div>
    </div>
    <template #footer>
      <div class="flex flex-wrap items-center justify-end gap-2">
        <BaseButton variant="outline" :icon="false" @click="closeProject">Close</BaseButton>
        <a
          v-if="selected?.url && safeProjectHref(selected.url) && isExternal(selected.url)"
          :href="safeProjectHref(selected.url) ?? undefined"
          target="_blank"
          rel="noopener noreferrer"
          class="inline-flex h-11 min-h-11 items-center justify-center gap-1.5 rounded-xl bg-primary px-4 text-sm font-medium text-on-primary"
        >
          {{ linkLabel(selected.url) }}
          <span class="sr-only">(opens in new tab)</span>
        </a>
        <RouterLink
          v-else-if="selected?.url && safeProjectHref(selected.url)"
          :to="safeProjectHref(selected.url)!"
          class="inline-flex h-11 min-h-11 items-center justify-center rounded-xl bg-primary px-4 text-sm font-medium text-on-primary"
          @click="closeProject"
        >
          {{ linkLabel(selected.url) }}
        </RouterLink>
      </div>
    </template>
  </BaseModal>
</template>
