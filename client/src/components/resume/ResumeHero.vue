<script setup lang="ts">
import { computed } from "vue";

import CopyIcon from "@/components/icons/CopyIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import LayersIcon from "@/components/icons/LayersIcon.vue";
import LocationIcon from "@/components/icons/LocationIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { useClipboard } from "@/composables/useClipboard";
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
    downloadLabel: "download CV",
    isDownloadingCv: false,
    showPrintFallback: false,
  },
);

const emit = defineEmits<{
  inquiry: [];
  download: [];
  print: [];
}>();

const { copy } = useClipboard();

const email = computed(() => props.resume.links.email?.trim() ?? "");
const stackHint = computed(() => {
  const items = props.resume.skills.flatMap((group) => group.items);
  const picked = items.filter((item) => /python|fastapi|vue|typescript/i.test(item)).slice(0, 2);
  return picked.length ? picked.join(" / ") : items.slice(0, 2).join(" / ");
});
const locationLabel = computed(() => {
  const raw = props.resume.location?.trim() ?? "";
  return raw
    .split(",")
    .map((part) => {
      const value = part.trim();
      if (!value) return "";
      return value.charAt(0).toLocaleUpperCase() + value.slice(1);
    })
    .filter(Boolean)
    .join(", ");
});
const subtitle = computed(() => props.resume.tagline?.trim() || props.resume.bio);

async function copyEmail(): Promise<void> {
  if (!email.value) return;
  await copy(email.value);
}
</script>

<template>
  <header class="resume-hero pb-10 pt-10 sm:pt-16">
    <div class="resume-hero-copy space-y-6">
      <p class="sr-only">{{ resume.name }}</p>
      <ul class="m-0 flex list-none flex-wrap items-center gap-2 p-0">
        <li
          v-if="locationLabel"
          class="inline-flex items-center gap-1.5 rounded-full border border-surface-border bg-surface-card px-3 py-1 text-xs font-medium text-surface-light"
          :title="`location: ${locationLabel}`"
          :aria-label="`location: ${locationLabel}`"
        >
          <LocationIcon class-name="size-3.5 shrink-0 text-surface-muted" />
          <span class="font-normal text-surface-muted">{{ locationLabel }}</span>
        </li>
        <li
          v-if="stackHint"
          class="inline-flex items-center gap-1.5 rounded-full border border-surface-border bg-surface-card px-3 py-1 text-xs font-medium text-surface-light"
          :title="`stack: ${stackHint}`"
          :aria-label="`stack: ${stackHint}`"
        >
          <LayersIcon class-name="size-3.5 shrink-0 text-surface-muted" />
          <span class="font-normal text-surface-muted">{{ stackHint }}</span>
        </li>
        <li
          v-if="resume.availability"
          class="inline-flex items-center gap-1.5 rounded-full border border-status-success/30 bg-status-success/10 px-3 py-1 text-xs font-medium text-status-success"
        >
          <span class="relative flex size-2" aria-hidden="true">
            <span
              class="absolute inline-flex size-full animate-ping rounded-full bg-status-success opacity-75 motion-reduce:animate-none"
            />
            <span class="relative inline-flex size-2 rounded-full bg-status-success" />
          </span>
          status: {{ resume.availability }}
        </li>
      </ul>

      <div class="space-y-3">
        <h1
          class="text-balance font-semibold tracking-tight text-surface-light"
          style="
            font-size: var(--text-editorial-hero, clamp(2.25rem, 5vw, 3.75rem));
            line-height: var(--text-editorial-hero-leading, 1.08);
            letter-spacing: var(--text-editorial-hero-tracking, -0.03em);
          "
        >
          {{ resume.title }}
        </h1>
        <p v-if="subtitle" class="text-lg leading-relaxed text-surface-muted sm:text-xl">
          {{ subtitle }}
        </p>
        <p
          v-if="resume.bio && resume.bio !== subtitle"
          class="text-base leading-relaxed text-surface-sage"
        >
          {{ resume.bio }}
        </p>
      </div>

      <div class="flex w-fit max-w-full flex-wrap items-center gap-2 print:hidden">
        <a
          href="#projects"
          class="inline-flex h-11 min-h-11 items-center justify-center gap-2 rounded-xl border border-primary bg-primary px-5 text-sm font-medium text-on-primary transition-colors hover:brightness-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
        >
          explore projects
        </a>
        <BaseButton v-if="email" variant="outline" size="sm" :icon="false" @click="copyEmail">
          <CopyIcon class-name="size-4 shrink-0 text-surface-muted" />
          copy email
        </BaseButton>
        <BaseButton
          variant="hero"
          size="sm"
          :icon="false"
          :disabled="isDownloadingCv"
          :loading="isDownloadingCv"
          @click="emit('download')"
        >
          <DownloadIcon class-name="size-4 shrink-0" />
          {{ isDownloadingCv ? "downloading…" : downloadLabel }}
        </BaseButton>
      </div>

      <p v-if="showPrintFallback" class="text-meta print:hidden" role="status">
        PDF unavailable.
        <button
          type="button"
          class="ml-1 inline-flex min-h-11 items-center gap-1 rounded px-1 text-surface-light underline underline-offset-4 hover:text-surface-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
          @click="emit('print')"
        >
          <DownloadIcon class-name="size-3.5 shrink-0" />
          Print page instead
        </button>
      </p>
    </div>
  </header>
</template>
