<script setup lang="ts">
import { RouterLink } from "vue-router";

import ExternalLinkIcon from "@/components/icons/ExternalLinkIcon.vue";
import CaseStudyDiagram from "@/components/resume/diagrams/CaseStudyDiagram.vue";
import Spoiler from "@/components/ui/Spoiler.vue";
import { Card } from "@/components/ui/card";
import { PORTFOLIO_CV_CHIP_CLASS } from "@/constants/portfolioSections";
import type { Project } from "@/types";

withDefaults(
  defineProps<{
    projects: Project[];
    layout?: "grid" | "stack";
  }>(),
  {
    layout: "grid",
  },
);

function isExternal(url: string): boolean {
  return /^https?:\/\//i.test(url);
}

/** Hostnames that count as a source repository (not docs or pages sites). */
const REPO_HOST_SUFFIXES = ["github.com", "gitlab.com", "codeberg.org"] as const;

function isRepoHost(hostname: string): boolean {
  const host = hostname.toLowerCase();
  return REPO_HOST_SUFFIXES.some((suffix) => host === suffix || host.endsWith(`.${suffix}`));
}

/** Short label for recruiters — avoid dumping the raw URL. */
function linkLabel(url: string): string {
  try {
    const parsed = new URL(url, "https://example.invalid");
    if (isRepoHost(parsed.hostname)) {
      return "Repository";
    }
    const path = parsed.pathname.toLowerCase();
    if (path.includes("/reference/security") || path.endsWith("security.html")) {
      return "Security docs";
    }
  } catch {
    // relative or non-URL path — fall through
  }
  return isExternal(url) ? "Live site" : "Open";
}
</script>

<template>
  <div
    class="case-study-list grid grid-cols-1 gap-4"
    :class="layout === 'grid' ? 'md:grid-cols-2' : ''"
  >
    <Card
      v-for="proj in projects"
      :key="proj.slug"
      as="article"
      surface="card"
      padding="none"
      bordered
      class="cv-print-entry min-w-0 overflow-hidden transition-colors hover:border-surface-mid/60"
    >
      <CaseStudyDiagram :project="proj" />

      <div class="flex flex-col gap-3 p-4 sm:p-5">
        <h3 class="card-title text-balance">{{ proj.name }}</h3>
        <p class="text-body text-pretty">{{ proj.description }}</p>

        <div v-if="proj.result" class="text-sm">
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-tertiary">
            Result
          </p>
          <p class="mt-0.5 text-sm leading-relaxed text-surface-light">{{ proj.result }}</p>
        </div>

        <Spoiler v-if="proj.problem || proj.approach" label="Problem & approach">
          <dl class="mt-3 space-y-2 border-t border-surface-border pt-3">
            <div v-if="proj.problem">
              <dt class="text-label text-tertiary">Problem</dt>
              <dd class="text-body mt-0.5">{{ proj.problem }}</dd>
            </div>
            <div v-if="proj.approach">
              <dt class="text-label text-tertiary">Approach</dt>
              <dd class="text-body mt-0.5">{{ proj.approach }}</dd>
            </div>
          </dl>
        </Spoiler>

        <div class="flex flex-wrap gap-1.5">
          <span v-for="t in proj.tech" :key="t" :class="[PORTFOLIO_CV_CHIP_CLASS, 'text-xs']">
            {{ t }}
          </span>
        </div>

        <p v-if="proj.url" class="mt-1">
          <a
            v-if="isExternal(proj.url)"
            :href="proj.url"
            target="_blank"
            rel="noopener noreferrer"
            class="text-link inline-flex items-center gap-1 text-sm font-medium"
          >
            {{ linkLabel(proj.url) }}
            <ExternalLinkIcon class-name="size-3.5 shrink-0" />
            <span class="sr-only">(opens in new tab)</span>
          </a>
          <RouterLink v-else :to="proj.url" class="text-link inline-flex items-center gap-1 text-sm font-medium">
            {{ linkLabel(proj.url) }}
          </RouterLink>
        </p>
      </div>
    </Card>
  </div>
</template>
