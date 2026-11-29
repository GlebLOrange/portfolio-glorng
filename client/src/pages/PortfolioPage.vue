<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, onUnmounted, ref } from "vue";
import { RouterLink } from "vue-router";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import FeedbackModal from "@/components/feedback/FeedbackModal.vue";
import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import EducationList from "@/components/resume/EducationList.vue";
import GitHubReposStrip from "@/components/resume/GitHubReposStrip.vue";
import PortfolioGlance from "@/components/resume/PortfolioGlance.vue";
import SkillsGrid from "@/components/resume/SkillsGrid.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import { useCachedApi } from "@/composables/useCachedApi";
import { buildContactLinks } from "@/constants/contactMeta";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import type { PublicGitHubRepo, ResumeData } from "@/types";

/** ponytail: hide a one-card gallery — looks thin without a peer */
const MIN_GITHUB_STRIP_REPOS = 2;

/** Page-local warm wash (Figma layout + gray→pale-orange). */
const PAGE_WASH =
  "min-h-screen bg-gradient-to-br from-neutral-100 via-stone-100 to-orange-100 text-stone-900";
const SURFACE = "rounded-3xl border border-orange-200/60 bg-white/80 shadow-sm";
const FOCUS =
  "outline-none focus-visible:ring-2 focus-visible:ring-orange-400/50";
const CTA_PRIMARY =
  "inline-flex min-h-11 items-center gap-2 rounded-lg bg-orange-500 px-5 py-3 text-sm font-semibold text-white transition-colors hover:bg-orange-400";
const CTA_SECONDARY =
  "inline-flex min-h-11 items-center rounded-lg border border-orange-200/80 bg-white/90 px-5 py-3 text-sm font-semibold text-stone-700 transition-colors hover:border-orange-300 hover:text-stone-900";

const ExperienceList = defineAsyncComponent(() => import("@/components/resume/ExperienceList.vue"));
const CaseStudies = defineAsyncComponent(() => import("@/components/resume/CaseStudies.vue"));

const {
  data: resumeApi,
  loading: resumeLoading,
  fetch: fetchResume,
} = useCachedApi<ResumeData>("/resume");
const apiError = ref(false);
const contactModal = ref<"inquiry" | null>(null);
/** Filled via GET /github/repos when /resume returned a cold-cache empty strip. */
const githubReposExtra = ref<PublicGitHubRepo[] | null>(null);
let cancelGithubIdle: (() => void) | null = null;

const resume = computed(() => resumeApi.value ?? RESUME_FALLBACK);
const contactLinks = computed(() => buildContactLinks(resume.value.links));
const education = computed(() => resume.value.education ?? []);
const currentRole = computed(() => resume.value.experience[0] ?? null);
const githubProfileUrl = computed(() => resume.value.links.github);
const sectionLinks = [
  { id: "about", label: "about" },
  { id: "case-studies", label: "case studies" },
  { id: "experience", label: "experience" },
  { id: "skills", label: "skills" },
  { id: "contacts", label: "contacts" },
] as const;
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
  // Hide a one-card gallery — looks thin without a peer.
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
  <main :class="PAGE_WASH" :aria-busy="resumeLoading && !resumeApi">
    <div v-if="apiError" class="mx-auto max-w-6xl px-6 pt-6 print:hidden">
      <ErrorState
        message="Using cached portfolio data — live sync unavailable."
        show-retry
        retry-label="retry sync"
        retry-icon="sync"
        @retry="loadResume"
      />
    </div>

    <div class="mx-auto max-w-6xl px-6 pb-16 pt-8">
      <header :class="['mb-10 overflow-hidden', SURFACE]">
        <div
          class="flex flex-col gap-5 border-b border-orange-200/60 px-6 py-5 lg:flex-row lg:items-center lg:justify-between"
        >
          <div>
            <p class="text-lg font-bold tracking-tight text-stone-800">{{ resume.name }}</p>
            <p class="text-sm text-stone-600">public CV + working sample platform</p>
          </div>
          <nav class="flex flex-wrap gap-2" aria-label="portfolio sections">
            <a
              v-for="link in sectionLinks"
              :key="link.id"
              :href="`#${link.id}`"
              :class="[
                'rounded-full border border-orange-200/70 bg-orange-50/80 px-3 py-2 text-sm font-medium text-stone-700 transition-colors hover:border-orange-300 hover:text-stone-900',
                FOCUS,
              ]"
            >
              {{ link.label }}
            </a>
          </nav>
        </div>

        <div class="grid gap-8 px-6 py-8 lg:grid-cols-[minmax(0,1fr)_19rem] lg:px-8 lg:py-10">
          <div class="space-y-6">
            <div class="space-y-3">
              <p class="text-sm font-semibold uppercase tracking-[0.24em] text-orange-700">resume</p>
              <h1 class="max-w-3xl text-pretty text-4xl font-bold tracking-tight text-stone-950 sm:text-5xl">
                {{ resume.title }}
              </h1>
              <p class="max-w-3xl text-lg leading-8 text-stone-600">
                {{ resume.tagline }}
              </p>
            </div>

            <div class="flex flex-wrap gap-3">
              <button
                type="button"
                :class="[CTA_PRIMARY, FOCUS]"
                @click="contactModal = 'inquiry'"
              >
                <ChevronIcon class-name="size-3.5 shrink-0" />
                send inquiry
              </button>
              <a href="#case-studies" :class="[CTA_SECONDARY, FOCUS]">
                review work
              </a>
            </div>

            <div class="grid gap-4 sm:grid-cols-3">
              <div class="rounded-2xl border border-orange-200/50 bg-orange-50/40 p-4">
                <p class="text-xs font-semibold uppercase tracking-[0.2em] text-orange-700">stack</p>
                <p class="mt-2 text-sm font-medium text-stone-900">Python · FastAPI · Vue</p>
              </div>
              <div class="rounded-2xl border border-orange-200/50 bg-orange-50/40 p-4">
                <p class="text-xs font-semibold uppercase tracking-[0.2em] text-orange-700">focus</p>
                <p class="mt-2 text-sm font-medium text-stone-900">APIs · auth · ops</p>
              </div>
              <div class="rounded-2xl border border-orange-200/50 bg-orange-50/40 p-4">
                <p class="text-xs font-semibold uppercase tracking-[0.2em] text-orange-700">location</p>
                <p class="mt-2 text-sm font-medium text-stone-900">{{ resume.location }}</p>
              </div>
            </div>
          </div>

          <aside
            class="rounded-3xl border border-orange-300/50 bg-gradient-to-br from-orange-500 to-orange-600 p-6 text-white shadow-sm"
          >
            <p class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-100">
              availability
            </p>
            <p class="mt-3 text-lg font-semibold text-white">
              {{ resume.availability || "Open to full-time / contract" }}
            </p>
            <p class="mt-2 text-sm leading-6 text-orange-50/90">EU timezone · usually reply within 24h</p>
            <p class="mt-5 text-sm font-medium text-orange-50">this site is the sample</p>
            <p
              v-if="currentRole"
              class="mt-6 border-t border-white/20 pt-5 text-sm leading-6 text-orange-50/90"
            >
              now: {{ currentRole.role }} · {{ currentRole.company }} · {{ currentRole.period }}
            </p>
          </aside>
        </div>
      </header>

      <section id="about" :class="['mb-10 scroll-mt-28 p-6 lg:p-8', SURFACE]">
        <div class="mb-5 flex items-center gap-3">
          <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
          <h2 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">about</h2>
        </div>
        <div class="grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(0,0.8fr)]">
          <div class="space-y-4">
            <p class="text-base leading-8 text-stone-700">
              {{ resume.bio }}
            </p>
            <aside
              v-if="resume.hiring_note"
              class="rounded-2xl border border-orange-200/70 bg-orange-50/60 p-4 text-sm leading-7 text-stone-700"
            >
              <p class="mb-1 text-xs font-semibold uppercase tracking-[0.2em] text-orange-800">
                for recruiters
              </p>
              {{ resume.hiring_note }}
            </aside>
          </div>
          <div class="rounded-2xl border border-orange-200/50 bg-orange-50/30 p-5">
            <PortfolioGlance :resume="resume" />
          </div>
        </div>
      </section>

      <section id="case-studies" :class="['mb-10 scroll-mt-28 p-6 lg:p-8', SURFACE]">
        <div class="mb-5 flex items-center gap-3">
          <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
          <h2 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">
            case studies
          </h2>
        </div>
        <Suspense>
          <CaseStudies :projects="resume.projects" />
          <template #fallback>
            <div class="min-h-[28rem] space-y-4" aria-hidden="true">
              <div v-for="n in 3" :key="n" class="h-36 animate-pulse rounded-2xl bg-orange-50" />
            </div>
          </template>
        </Suspense>
        <div v-if="highlightedRepos.length" class="mt-8 print:hidden">
          <GitHubReposStrip :repos="highlightedRepos" :profile-url="githubProfileUrl" />
        </div>
      </section>

      <section id="experience" :class="['mb-10 scroll-mt-28 p-6 lg:p-8', SURFACE]">
        <div class="mb-5 flex items-center gap-3">
          <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
          <h2 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">
            experience
          </h2>
        </div>
        <Suspense>
          <ExperienceList :experience="resume.experience" />
          <template #fallback>
            <div class="min-h-[28rem] space-y-4" aria-hidden="true">
              <div v-for="n in 3" :key="n" class="h-36 animate-pulse rounded-2xl bg-orange-50" />
            </div>
          </template>
        </Suspense>
      </section>

      <section id="skills" :class="['mb-10 scroll-mt-28 p-6 lg:p-8', SURFACE]">
        <div class="mb-5 flex items-center gap-3">
          <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
          <h2 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">skills</h2>
        </div>
        <SkillsGrid :skills="resume.skills" />
      </section>

      <section
        v-if="education.length > 0"
        id="education"
        :class="['mb-10 scroll-mt-28 p-6 lg:p-8', SURFACE]"
      >
        <div class="mb-5 flex items-center gap-3">
          <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
          <h2 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">
            education
          </h2>
        </div>
        <EducationList :education="education" />
      </section>

      <section id="contacts" :class="['scroll-mt-28 p-6 lg:p-8', SURFACE]">
        <div class="mb-5 flex items-center gap-3">
          <span class="h-4 w-1 rounded-full bg-orange-500" aria-hidden="true" />
          <h2 class="text-xs font-semibold uppercase tracking-[0.24em] text-orange-700">contacts</h2>
        </div>
        <p class="max-w-2xl text-base leading-8 text-stone-700">
          open to full-time and contract — usually reply within 24h (EU timezone). fastest:
          telegram or email.
        </p>
        <div class="mb-6 mt-5 flex flex-wrap items-center gap-3">
          <button
            type="button"
            :class="[CTA_PRIMARY, FOCUS, 'print:hidden']"
            @click="contactModal = 'inquiry'"
          >
            <ChevronIcon class-name="size-3.5 shrink-0" />
            send inquiry
          </button>
          <RouterLink to="/tools" :class="[CTA_SECONDARY, FOCUS]">
            browse tools
          </RouterLink>
        </div>
        <div class="flex flex-wrap gap-4">
          <ContactLinkChip v-for="link in contactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>

    <!-- Sync import + page-root mount: first CTA click opens without async delay -->
    <FeedbackModal
      :open="contactModal === 'inquiry'"
      intent="inquiry"
      @close="contactModal = null"
    />
  </main>
</template>
