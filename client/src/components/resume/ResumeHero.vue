<script setup lang="ts">
import { computed } from "vue";

import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import ResumeArchPreview from "@/components/resume/ResumeArchPreview.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { PORTFOLIO_CV_CHIP_CLASS } from "@/constants/portfolioSections";
import type { Experience, ResumeData } from "@/types";

const props = withDefaults(
  defineProps<{
    resume: ResumeData;
    currentRole?: Experience | null;
    downloadLabel?: string;
    isDownloadingCv?: boolean;
    showPrintFallback?: boolean;
  }>(),
  {
    currentRole: null,
    downloadLabel: "Download PDF",
    isDownloadingCv: false,
    showPrintFallback: false,
  },
);

const emit = defineEmits<{
  inquiry: [];
  download: [];
  print: [];
}>();

const coreStackChips = computed(() => {
  const flat = props.resume.skills.flatMap((group) => group.items);
  const seen = new Set<string>();
  const picked: string[] = [];
  for (const item of flat) {
    const key = item.toLowerCase();
    if (seen.has(key)) continue;
    seen.add(key);
    picked.push(item);
    if (picked.length >= 5) break;
  }
  return picked;
});
</script>

<template>
  <header
    class="resume-hero grid items-stretch gap-8 pb-8 pt-6 lg:grid-cols-[minmax(0,1fr)_21rem] lg:pt-10"
  >
    <div class="resume-hero-copy flex flex-col justify-center space-y-5">
      <div class="space-y-3">
        <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-tertiary">
          {{ resume.title }}
        </p>
        <h1
          class="text-balance font-bold tracking-tight text-surface-light"
          style="
            font-size: var(--text-editorial-hero, clamp(2.1rem, 4vw, 3rem));
            line-height: var(--text-editorial-hero-leading, 1.12);
            letter-spacing: var(--text-editorial-hero-tracking, -0.03em);
          "
        >
          {{ resume.name }}
        </h1>
        <p v-if="resume.tagline" class="max-w-2xl text-lg leading-relaxed text-surface-sage">
          {{ resume.tagline }}
        </p>
      </div>

      <ul v-if="coreStackChips.length" class="m-0 flex list-none flex-wrap gap-2 p-0">
        <li v-for="tech in coreStackChips" :key="tech" :class="[PORTFOLIO_CV_CHIP_CLASS, 'text-xs']">
          {{ tech }}
        </li>
      </ul>

      <div class="flex flex-wrap items-center gap-3 pt-1 print:hidden">
        <BaseButton variant="hero" :icon="false" @click="emit('inquiry')">
          <PaperPlaneIcon class-name="size-4 shrink-0" />
          Send inquiry
        </BaseButton>
        <BaseButton
          variant="outline"
          :icon="false"
          :disabled="isDownloadingCv"
          :loading="isDownloadingCv"
          @click="emit('download')"
        >
          <DownloadIcon class-name="size-4 shrink-0" />
          {{ isDownloadingCv ? "Downloading…" : downloadLabel }}
        </BaseButton>
      </div>

      <p v-if="showPrintFallback" class="text-meta print:hidden" role="status">
        PDF unavailable.
        <button
          type="button"
          class="ml-1 inline-flex items-center gap-1 rounded text-tertiary underline underline-offset-4 hover:text-surface-light focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
          @click="emit('print')"
        >
          <DownloadIcon class-name="size-3.5 shrink-0" />
          Print page instead
        </button>
      </p>
    </div>

    <div class="resume-hero-aside min-w-0">
      <ResumeArchPreview :resume="resume" :current-role="currentRole" />
    </div>
  </header>
</template>
