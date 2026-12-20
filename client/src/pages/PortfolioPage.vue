<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref } from "vue";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import FeedbackModal from "@/components/feedback/FeedbackModal.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import EducationList from "@/components/resume/EducationList.vue";
import GitHubReposStrip from "@/components/resume/GitHubReposStrip.vue";
import PortfolioGlance from "@/components/resume/PortfolioGlance.vue";
import SkillsGrid from "@/components/resume/SkillsGrid.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import { useCachedApi } from "@/composables/useCachedApi";
import { useNotify } from "@/composables/useNotify";
import { buildContactLinks } from "@/constants/contactMeta";
import { PORTFOLIO_SECTION_LINKS } from "@/constants/portfolioSections";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import type { PublicGitHubRepo, ResumeData } from "@/types";
import { getApiErrorMessageFromBlob } from "@/types/api";
import { downloadResumeExport } from "@/utils/resumeDownload";

/** ponytail: hide a one-card gallery — looks thin without a peer */
const MIN_GITHUB_STRIP_REPOS = 2;

const ExperienceList = defineAsyncComponent(() => import("@/components/resume/ExperienceList.vue"));
const CaseStudies = defineAsyncComponent(() => import("@/components/resume/CaseStudies.vue"));

const {
  data: resumeApi,
  loading: resumeLoading,
  fetch: fetchResume,
} = useCachedApi<ResumeData>("/resume");
const apiError = ref(false);
const inquiryOpen = ref(false);
const isDownloadingCv = ref(false);
const showPrintFallback = ref(false);
const { toast } = useNotify();
/** Filled via GET /github/repos when /resume returned a cold-cache empty strip. */
const githubReposExtra = ref<PublicGitHubRepo[] | null>(null);
let cancelGithubIdle: (() => void) | null = null;

const resume = computed(() => resumeApi.value ?? RESUME_FALLBACK);
const contactLinks = computed(() => buildContactLinks(resume.value.links));
const emailContact = computed(() => contactLinks.value.find((link) => link.id === "email"));
const otherContactLinks = computed(() => contactLinks.value.filter((link) => link.id !== "email"));
const education = computed(() => resume.value.education ?? []);
const currentRole = computed(() => resume.value.experience[0] ?? null);
const githubProfileUrl = computed(() => resume.value.links.github);
const sectionLinks = computed(() =>
  PORTFOLIO_SECTION_LINKS.filter(
    (link) => link.href !== "#education" || education.value.length > 0,
  ),
);
const highlightedRepos = computed(() => {
  const fromResume = resume.value.github?.repos ?? [];
  const repos = fromResume.length > 0 ? fromResume : (githubReposExtra.value ?? []);
  const profileLogin = resume.value.github?.username?.toLowerCase() ?? "";
  const publicRepos = repos.filter((repo) => {
    if (repo.fork || repo.private) return false;
    // GitHub profile README repo is not an engineering sample.
    if (profileLogin && repo.name.toLowerCase() === profileLogin) return false;
    return true;
  });
  if (publicRepos.length < MIN_GITHUB_STRIP_REPOS) {
    return [];
  }
  return publicRepos.slice(0, 4);
});

async function loadResume(): Promise<void> {
  apiError.value = false;
  try {
    await fetchResume();
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
    apiError.value = true;
  }
}

function runWhenIdle(task: () => void): () => void {
  if (typeof window !== "undefined" && "requestIdleCallback" in window) {
    const id = window.requestIdleCallback(() => task(), { timeout: 2500 });
    return () => window.cancelIdleCallback(id);
  }
  const id = globalThis.setTimeout(task, 0);
  return () => globalThis.clearTimeout(id);
}

async function loadGithubReposIfNeeded(): Promise<void> {
  if ((resume.value.github?.repos.length ?? 0) > 0) return;
  try {
    const { api } = await import("@/composables/useApi");
    const { data } = await api.get<PublicGitHubRepo[]>("/github/repos");
    githubReposExtra.value = data;
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
  }
}

async function downloadCv(): Promise<void> {
  if (isDownloadingCv.value) return;
  isDownloadingCv.value = true;
  showPrintFallback.value = false;
  try {
    await downloadResumeExport();
  } catch (err) {
    toast(await getApiErrorMessageFromBlob(err, "Failed to download CV"), "error");
    // ponytail: no static PDF — offer print only when the user chooses it
    showPrintFallback.value = true;
  } finally {
    isDownloadingCv.value = false;
  }
}

function printPage(): void {
  window.print();
}

onMounted(() => {
  void loadResume().then(() => {
    cancelGithubIdle = runWhenIdle(() => {
      void loadGithubReposIfNeeded();
    });
  });
});

onUnmounted(() => {
  cancelGithubIdle?.();
  cancelGithubIdle = null;
});
</script>

<template>
  <div class="portfolio-cv bg-page text-surface-light" :aria-busy="resumeLoading && !resumeApi">
    <div v-if="apiError" class="mx-auto max-w-5xl px-6 pt-4 print:hidden">
      <ErrorState
        compact
        message="Couldn’t load live resume data — showing cached portfolio."
        show-retry
        retry-label="retry"
        @retry="loadResume"
      />
    </div>

    <div class="mx-auto max-w-5xl px-6 py-12">
      <header
        class="mb-10 overflow-hidden rounded-lg border border-surface-border bg-surface-card"
      >
        <div class="grid gap-8 px-6 py-8 lg:grid-cols-[minmax(0,1fr)_19rem] lg:px-8 lg:py-12">
          <div class="space-y-6">
            <div class="space-y-3">
              <h1 class="max-w-3xl text-pretty text-3xl font-bold tracking-tight text-surface-light">
                {{ resume.name }}
              </h1>
              <p class="max-w-3xl text-xl font-medium leading-snug text-tertiary">
                {{ resume.title }}
              </p>
              <p class="max-w-3xl text-lg leading-8 text-surface-light">
                {{ resume.tagline }}
              </p>
            </div>

            <nav class="flex flex-wrap gap-2" aria-label="portfolio sections">
              <a
                v-for="link in sectionLinks"
                :key="link.href"
                :href="link.href"
                class="rounded-lg border border-transparent bg-surface-grid px-3 py-2 text-sm font-medium text-surface-sage transition-colors hover:border-surface-border hover:text-surface-light outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
              >
                {{ link.label }}
              </a>
            </nav>

            <div class="flex flex-wrap gap-3 print:hidden">
              <button type="button" class="cta-hero gap-2" @click="inquiryOpen = true">
                <PaperPlaneIcon class-name="size-3.5 shrink-0" />
                send inquiry
              </button>
              <button
                type="button"
                class="cta-secondary gap-2"
                :disabled="isDownloadingCv"
                @click="downloadCv"
              >
                <DownloadIcon class-name="size-3.5 shrink-0" />
                {{ isDownloadingCv ? "downloading…" : "download PDF" }}
              </button>
            </div>
            <p v-if="showPrintFallback" class="text-meta print:hidden" role="status">
              PDF unavailable.
              <button
                type="button"
                class="ml-1 inline-flex items-center gap-1 underline underline-offset-4 text-accent-coral hover:text-surface-light focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral rounded"
                @click="printPage"
              >
                <DownloadIcon class-name="size-3.5 shrink-0" />
                print page instead
              </button>
            </p>

            <div class="grid gap-4 sm:grid-cols-3">
              <div class="rounded-lg border border-surface-border bg-surface-grid p-4">
                <p class="text-xs font-semibold uppercase tracking-[0.2em] text-custom">stack</p>
                <p class="mt-2 text-sm font-medium text-surface-light">Python · FastAPI · Vue</p>
              </div>
              <div class="rounded-lg border border-surface-border bg-surface-grid p-4">
                <p class="text-xs font-semibold uppercase tracking-[0.2em] text-custom">focus</p>
                <p class="mt-2 text-sm font-medium text-surface-light">APIs · auth · ops</p>
              </div>
              <div class="rounded-lg border border-surface-border bg-surface-grid p-4">
                <p class="text-xs font-semibold uppercase tracking-[0.2em] text-custom">location</p>
                <p class="mt-2 text-sm font-medium text-surface-light">{{ resume.location }}</p>
              </div>
            </div>
          </div>

          <aside class="rounded-lg border border-surface-border bg-surface-grid p-6">
            <p class="text-xs font-semibold uppercase tracking-[0.24em] text-tertiary">
              availability
            </p>
            <p class="mt-3 text-lg font-semibold text-surface-light">
              {{ resume.availability || "Open to full-time / contract" }}
            </p>
            <p class="mt-2 text-sm leading-6 text-surface-sage">
              EU timezone · usually reply within 24h
            </p>
            <p
              v-if="currentRole"
              class="mt-6 border-t border-surface-border pt-5 text-sm leading-6 text-surface-sage"
            >
              now: {{ currentRole.role }} · {{ currentRole.company }} · {{ currentRole.period }}
            </p>
          </aside>
        </div>
      </header>

      <section
        id="about"
        class="mb-10 h-fit scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-5 lg:p-6"
      >
        <div class="mb-4 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">about</h2>
        </div>
        <div class="grid w-full grid-cols-1 items-stretch gap-4 lg:grid-cols-[minmax(0,1fr)_auto]">
          <div class="flex h-full min-w-0 flex-col gap-3">
            <p class="text-base leading-7 text-surface-sage">
              {{ resume.bio }}
            </p>
            <aside
              v-if="resume.hiring_note"
              class="flex min-h-0 flex-1 flex-col rounded-lg border border-surface-border bg-surface-grid p-3 text-sm leading-6 text-surface-sage"
            >
              <p class="mb-1 text-xs font-semibold uppercase tracking-[0.2em] text-tertiary">
                for recruiters
              </p>
              {{ resume.hiring_note }}
            </aside>
          </div>
          <PortfolioGlance class="h-full w-max max-w-full" :resume="resume" />
        </div>
      </section>

      <section
        id="case-studies"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">case studies</h2>
        </div>
        <Suspense>
          <CaseStudies :projects="resume.projects" />
          <template #fallback>
            <div class="min-h-[28rem] space-y-4" aria-hidden="true">
              <div v-for="n in 3" :key="n" class="h-36 animate-pulse rounded-lg bg-surface-grid" />
            </div>
          </template>
        </Suspense>
        <div v-if="highlightedRepos.length" class="mt-8 print:hidden">
          <GitHubReposStrip :repos="highlightedRepos" :profile-url="githubProfileUrl" />
        </div>
      </section>

      <section
        id="experience"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">experience</h2>
        </div>
        <p class="mb-5 text-sm leading-6 text-surface-sage">Independent work started in 2017.</p>
        <Suspense>
          <ExperienceList :experience="resume.experience" />
          <template #fallback>
            <div class="min-h-[28rem] space-y-4" aria-hidden="true">
              <div v-for="n in 3" :key="n" class="h-36 animate-pulse rounded-lg bg-surface-grid" />
            </div>
          </template>
        </Suspense>
      </section>

      <section
        id="skills"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">skills</h2>
        </div>
        <SkillsGrid :skills="resume.skills" />
      </section>

      <section
        v-if="education.length > 0"
        id="education"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">education</h2>
        </div>
        <EducationList :education="education" />
      </section>

      <section
        id="contacts"
        class="scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">
            contacts
          </h2>
        </div>
        <div class="flex flex-wrap items-center gap-3">
          <ContactLinkChip v-if="emailContact" :link="emailContact" />
          <button type="button" class="cta-secondary gap-2 print:hidden" @click="inquiryOpen = true">
            <PaperPlaneIcon class-name="size-3.5 shrink-0" />
            send inquiry
          </button>
          <ContactLinkChip v-for="link in otherContactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>

    <!-- Sync import + page-root mount: first CTA click opens without async delay -->
    <FeedbackModal :open="inquiryOpen" intent="inquiry" @close="inquiryOpen = false" />
  </div>
</template>
