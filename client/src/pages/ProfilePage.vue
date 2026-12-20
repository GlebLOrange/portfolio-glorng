<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted, ref, watch } from "vue";
import { useRoute } from "vue-router";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import FeedbackModal from "@/components/feedback/FeedbackModal.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import EducationList from "@/components/resume/EducationList.vue";
import SkillsGrid from "@/components/resume/SkillsGrid.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import { api } from "@/composables/useApi";
import { useClipboard } from "@/composables/useClipboard";
import { useNotify } from "@/composables/useNotify";
import { buildContactLinks } from "@/constants/contactMeta";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import type { ResumeData, ResumeProfileSelection } from "@/types";
import { getApiErrorMessageFromBlob } from "@/types/api";
import { applyPageSeo } from "@/utils/pageSeo";
import { downloadResumeExport } from "@/utils/resumeDownload";
import {
  appliedShareSelection,
  buildShareProfilePath,
  formatShareCutNote,
  hasShareFilters,
  parseShareCsv,
  profileSeoTitle,
  type ShareProfileSelection,
} from "@/utils/resumeShare";

const ExperienceList = defineAsyncComponent(() => import("@/components/resume/ExperienceList.vue"));
const CaseStudies = defineAsyncComponent(() => import("@/components/resume/CaseStudies.vue"));

const route = useRoute();
const loading = ref(true);
const apiError = ref(false);
const selection = ref<ResumeProfileSelection | null>(null);
const inquiryOpen = ref(false);
const isDownloadingCv = ref(false);
const showPrintFallback = ref(false);
const { toast } = useNotify();
const { copy, copied } = useClipboard();

const resume = computed<ResumeData>(() => selection.value?.resume ?? RESUME_FALLBACK);
const contactLinks = computed(() => buildContactLinks(resume.value.links));
const emailContact = computed(() => contactLinks.value.find((link) => link.id === "email"));
const otherContactLinks = computed(() => contactLinks.value.filter((link) => link.id !== "email"));
const education = computed(() => resume.value.education ?? []);
const certifications = computed(() => resume.value.certifications ?? []);
const languages = computed(() => resume.value.languages ?? []);
const currentRole = computed(() => resume.value.experience[0] ?? null);
const ignoredNote = computed(() => {
  const ignored = selection.value;
  if (!ignored) return "";
  const parts: string[] = [];
  if (ignored.ignored_skills.length) {
    parts.push(`unknown skills: ${ignored.ignored_skills.join(", ")}`);
  }
  if (ignored.ignored_projects.length) {
    parts.push(`unknown projects: ${ignored.ignored_projects.join(", ")}`);
  }
  if (ignored.ignored_sections.length) {
    parts.push(`unknown sections: ${ignored.ignored_sections.join(", ")}`);
  }
  return parts.join("; ");
});

const routeShareSelection = computed((): ShareProfileSelection => ({
  sections: parseShareCsv(route.query.sections),
  skills: parseShareCsv(route.query.skills),
  projects: parseShareCsv(route.query.projects),
}));

const hasRouteFilters = computed(() => hasShareFilters(routeShareSelection.value));

/** Cut line only after a successful filtered fetch — never on API fallback. */
const cutNote = computed(() => {
  if (apiError.value || !selection.value || !hasRouteFilters.value) return "";
  const applied = appliedShareSelection(routeShareSelection.value, selection.value);
  if (!hasShareFilters(applied)) return "";
  return formatShareCutNote(applied);
});

const downloadLabel = computed(() =>
  hasRouteFilters.value ? "download full PDF" : "download PDF",
);

const showSummary = computed(() => Boolean(resume.value.bio || resume.value.hiring_note));
const showSkills = computed(() => resume.value.skills.length > 0);
const showExperience = computed(() => resume.value.experience.length > 0);
const showProjects = computed(() => resume.value.projects.length > 0);
const showEducation = computed(() => education.value.length > 0);
const showCertifications = computed(() => certifications.value.length > 0);
const showLanguages = computed(() => languages.value.length > 0);
const showLinks = computed(() => contactLinks.value.length > 0);

function sharePathFromRoute(): string {
  return buildShareProfilePath(routeShareSelection.value);
}

function applyProfileSeo(data: ResumeData): void {
  const path = sharePathFromRoute();
  const descriptionParts = [data.bio || data.tagline || `${data.name} — ${data.title}`];
  const allSkills = data.skills.flatMap((group) => group.items).slice(0, 6);
  if (allSkills.length) {
    descriptionParts.push(`Skills: ${allSkills.join(", ")}.`);
  }
  const projectNames = data.projects.map((project) => project.name).slice(0, 3);
  if (projectNames.length) {
    descriptionParts.push(`Projects: ${projectNames.join(", ")}.`);
  }
  applyPageSeo({
    title: profileSeoTitle(data),
    description: descriptionParts.join(" ").slice(0, 300),
    path,
  });
}

async function loadProfile(): Promise<void> {
  loading.value = true;
  apiError.value = false;
  try {
    const params = new URLSearchParams();
    const sections = routeShareSelection.value.sections ?? [];
    const skills = routeShareSelection.value.skills ?? [];
    const projects = routeShareSelection.value.projects ?? [];
    if (sections.length) params.set("sections", sections.join(","));
    if (skills.length) params.set("skills", skills.join(","));
    if (projects.length) params.set("projects", projects.join(","));
    const query = params.toString();
    const { data } = await api.get<ResumeProfileSelection>(
      `/resume/profile${query ? `?${query}` : ""}`,
    );
    selection.value = data;
    applyProfileSeo(data.resume);
  } catch (err) {
    if (import.meta.env.DEV) console.error(err);
    apiError.value = true;
    selection.value = {
      resume: RESUME_FALLBACK,
      ignored_skills: [],
      ignored_projects: [],
      ignored_sections: [],
    };
    applyProfileSeo(RESUME_FALLBACK);
  } finally {
    loading.value = false;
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

async function copyShareLink(): Promise<void> {
  const path = sharePathFromRoute();
  const origin = typeof window !== "undefined" ? window.location.origin : "";
  await copy(`${origin}${path}`);
}

onMounted(() => {
  void loadProfile();
});

watch(
  () => [route.query.skills, route.query.projects, route.query.sections],
  () => {
    void loadProfile();
  },
);
</script>

<template>
  <div class="portfolio-cv bg-page text-surface-light" :aria-busy="loading">
    <div v-if="apiError" class="mx-auto max-w-5xl px-6 pt-4 print:hidden">
      <ErrorState
        compact
        message="Couldn’t load this profile — showing cached resume."
        show-retry
        retry-label="retry"
        @retry="loadProfile"
      />
    </div>

    <div
      v-if="cutNote"
      class="mx-auto max-w-5xl px-6 pt-4 print:hidden"
      role="status"
    >
      <div
        class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-surface-border bg-surface-card px-3 py-2"
      >
        <p class="text-meta min-w-0 flex-1">
          Shared cut · {{ cutNote }}
        </p>
        <button
          type="button"
          class="inline-flex min-h-11 shrink-0 items-center rounded-lg border border-surface-border bg-surface-grid px-3 text-sm font-medium text-surface-light outline-none hover:bg-surface-card focus-visible:ring-2 focus-visible:ring-accent-coral/50"
          @click="copyShareLink"
        >
          {{ copied ? "copied" : "copy link" }}
        </button>
      </div>
    </div>

    <div
      v-if="ignoredNote"
      class="mx-auto max-w-5xl px-6 pt-4 print:hidden"
      role="status"
    >
      <p class="text-meta rounded-lg border border-surface-border bg-surface-card px-3 py-2">
        Some share filters were ignored ({{ ignoredNote }}).
      </p>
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
              <p v-if="resume.tagline" class="max-w-3xl text-lg leading-8 text-surface-light">
                {{ resume.tagline }}
              </p>
            </div>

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
                {{ isDownloadingCv ? "downloading…" : downloadLabel }}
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
            <p v-if="resume.location" class="mt-5 text-sm font-medium text-surface-sage">
              {{ resume.location }}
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
        v-if="showSummary"
        id="about"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">about</h2>
        </div>
        <p v-if="resume.bio" class="mb-4 text-pretty text-base leading-8 text-surface-sage">
          {{ resume.bio }}
        </p>
        <aside
          v-if="resume.hiring_note"
          class="rounded-lg border border-surface-border bg-surface-grid p-4 text-sm leading-7 text-surface-sage"
        >
          <p class="mb-1 text-xs font-semibold uppercase tracking-[0.2em] text-tertiary">
            for recruiters
          </p>
          {{ resume.hiring_note }}
        </aside>
      </section>

      <section
        v-if="showProjects"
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
            <div class="h-40 animate-pulse rounded-lg bg-surface-grid" aria-hidden="true" />
          </template>
        </Suspense>
      </section>

      <section
        v-if="showExperience"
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
            <div class="h-40 animate-pulse rounded-lg bg-surface-grid" aria-hidden="true" />
          </template>
        </Suspense>
      </section>

      <section
        v-if="showSkills"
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
        v-if="showEducation"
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
        v-if="showCertifications"
        id="certifications"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">
            certifications
          </h2>
        </div>
        <ul class="m-0 list-none space-y-3 p-0">
          <li v-for="item in certifications" :key="item.name" class="text-surface-sage">
            <span class="font-medium text-surface-light">{{ item.name }}</span>
            <span v-if="item.issuer" class="text-meta"> — {{ item.issuer }}</span>
            <span v-if="item.period" class="text-meta"> ({{ item.period }})</span>
          </li>
        </ul>
      </section>

      <section
        v-if="showLanguages"
        id="languages"
        class="mb-10 scroll-mt-28 rounded-lg border border-surface-border bg-surface-card p-6 lg:p-8"
      >
        <div class="mb-5 flex items-center gap-2">
          <span class="h-4 w-1 shrink-0 rounded-[1px] bg-tertiary" aria-hidden="true" />
          <h2 class="text-sm font-semibold tracking-[0.24em] text-tertiary">languages</h2>
        </div>
        <ul class="m-0 list-none space-y-2 p-0">
          <li v-for="item in languages" :key="item.language" class="text-surface-sage">
            {{ item.language
            }}<span v-if="item.proficiency" class="text-meta"> — {{ item.proficiency }}</span>
          </li>
        </ul>
      </section>

      <section
        v-if="showLinks"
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

    <FeedbackModal :open="inquiryOpen" intent="inquiry" @close="inquiryOpen = false" />
  </div>
</template>
