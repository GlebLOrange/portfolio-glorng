<script setup lang="ts">
import { computed, defineAsyncComponent } from "vue";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import FeedbackModal from "@/components/feedback/FeedbackModal.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import EducationList from "@/components/resume/EducationList.vue";
import GitHubReposStrip from "@/components/resume/GitHubReposStrip.vue";
import ResumeAnchorBar from "@/components/resume/ResumeAnchorBar.vue";
import ResumeHero from "@/components/resume/ResumeHero.vue";
import ResumeLivePlatformCard from "@/components/resume/ResumeLivePlatformCard.vue";
import SkillsGrid from "@/components/resume/SkillsGrid.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { buildContactLinks } from "@/constants/contactMeta";
import { PORTFOLIO_SECTION_LINKS } from "@/constants/portfolioSections";
import type { PublicGitHubRepo, ResumeData } from "@/types";
import { isResumeSurface } from "@/utils/publicSurface";

const ExperienceList = defineAsyncComponent(() => import("@/components/resume/ExperienceList.vue"));
const CaseStudies = defineAsyncComponent(() => import("@/components/resume/CaseStudies.vue"));

const props = withDefaults(
  defineProps<{
    mode: "portfolio" | "profile";
    resume: ResumeData;
    loading?: boolean;
    inquiryOpen: boolean;
    isDownloadingCv?: boolean;
    showPrintFallback?: boolean;
    downloadLabel?: string;
    showLivePlatform?: boolean;
    highlightedRepos?: PublicGitHubRepo[];
    githubProfileUrl?: string;
  }>(),
  {
    loading: false,
    isDownloadingCv: false,
    showPrintFallback: false,
    downloadLabel: "download CV",
    showLivePlatform: true,
    highlightedRepos: () => [],
    githubProfileUrl: undefined,
  },
);

const emit = defineEmits<{
  "open-inquiry": [];
  "close-inquiry": [];
  download: [];
  print: [];
}>();

const contactLinks = computed(() => buildContactLinks(props.resume.links));
const emailContact = computed(() => contactLinks.value.find((link) => link.id === "email"));
const otherContactLinks = computed(() => contactLinks.value.filter((link) => link.id !== "email"));
const education = computed(() => props.resume.education ?? []);
const certifications = computed(() => props.resume.certifications ?? []);
const languages = computed(() => props.resume.languages ?? []);
const currentRole = computed(() => props.resume.experience[0] ?? null);

const showAbout = computed(() => Boolean(props.resume.bio || props.resume.hiring_note));
const showSkills = computed(() => props.resume.skills.length > 0);
const showProjects = computed(() => props.resume.projects.length > 0);
const showExperience = computed(() => props.resume.experience.length > 0);
const showEducation = computed(() => education.value.length > 0);
const showCertifications = computed(() => certifications.value.length > 0);
const showLanguages = computed(() => languages.value.length > 0);
const showContacts = computed(() => contactLinks.value.length > 0);
const showOverview = computed(() => showAbout.value || showSkills.value);
const renderLivePlatform = computed(
  () => !isResumeSurface && props.showLivePlatform && props.mode === "portfolio",
);

const sectionLinks = computed(() => {
  if (props.mode === "portfolio") return [];
  return PORTFOLIO_SECTION_LINKS.filter((link) => {
    if (link.href === "#about") return showOverview.value;
    if (link.href === "#stack") return showSkills.value;
    if (link.href === "#projects") return showProjects.value;
    if (link.href === "#experience") return showExperience.value;
    if (link.href === "#contact") return showContacts.value;
    return true;
  });
});
</script>

<template>
  <div
    class="portfolio-cv portfolio-cv--bento bg-page text-surface-light"
    data-surface="editorial"
    :aria-busy="loading"
  >
    <slot name="banners" />

    <div class="portfolio-bento-shell space-y-12">
      <nav
        aria-label="portfolio sections"
        class="sticky top-[calc(4.875rem+0.5rem)] z-20 hidden justify-center overflow-x-auto print:hidden md:flex"
      >
        <ul
          class="m-0 flex min-w-max list-none items-center gap-1 rounded-full border border-surface-border bg-surface-card/90 p-1 shadow-sm backdrop-blur-md"
        >
          <li v-for="link in PORTFOLIO_SECTION_LINKS" :key="link.href">
            <a
              :href="link.href"
              class="inline-flex min-h-9 items-center rounded-full px-3.5 py-1.5 text-sm font-medium text-surface-muted transition-colors hover:bg-page hover:text-surface-light focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
            >
              {{ link.label }}
            </a>
          </li>
        </ul>
      </nav>

      <section id="about" class="scroll-mt-36">
        <ResumeHero
          :resume="resume"
          :current-role="currentRole"
          :download-label="downloadLabel"
          :is-downloading-cv="isDownloadingCv"
          :show-print-fallback="showPrintFallback"
          @inquiry="emit('open-inquiry')"
          @download="emit('download')"
          @print="emit('print')"
        />

        <ResumeAnchorBar
          v-if="mode !== 'portfolio' && sectionLinks.length > 1"
          :links="sectionLinks"
        />
      </section>

      <section v-if="showSkills || resume.hiring_note" id="stack" class="scroll-mt-36">
        <span id="skills" class="sr-only" aria-hidden="true" />
        <div class="mb-6 flex items-center justify-between gap-3">
          <h2 class="font-mono text-sm uppercase tracking-wider text-surface-muted">
            Selected work & capabilities
          </h2>
        </div>
        <div class="grid grid-cols-1 gap-4 md:grid-cols-12">
          <div v-if="showSkills" class="min-w-0 md:col-span-7">
            <SkillsGrid :skills="resume.skills" layout="grid" />
          </div>
          <aside
            v-if="resume.hiring_note"
            class="philosophy-tile cv-print-entry relative flex min-w-0 flex-col justify-between overflow-hidden rounded-2xl border p-4 sm:p-5 md:col-span-5"
          >
            <div>
              <p
                class="mb-4 inline-flex items-center gap-1.5 rounded-md border border-white/20 bg-white/10 px-2.5 py-1 font-mono text-[11px] text-white/80"
              >
                hiring.note
                <span class="size-1.5 rounded-full bg-status-success" aria-hidden="true" />
              </p>
              <h3 class="mb-2 text-xl font-semibold tracking-tight">for recruiters</h3>
              <p class="text-sm leading-relaxed text-white/80">{{ resume.hiring_note }}</p>
            </div>
            <div class="mt-5 grid grid-cols-3 gap-2 border-t border-white/20 pt-4 text-sm">
              <div>
                <div class="text-xs text-white/60">focus</div>
                <div class="mt-0.5 font-medium">APIs & ops</div>
              </div>
              <div>
                <div class="text-xs text-white/60">base</div>
                <div class="mt-0.5 font-medium">{{ resume.location || "Remote" }}</div>
              </div>
              <div>
                <div class="text-xs text-white/60">status</div>
                <div class="mt-0.5 font-medium">{{ resume.availability || "Open" }}</div>
              </div>
            </div>
          </aside>
        </div>
      </section>

      <section v-if="showProjects" id="projects" class="scroll-mt-36 space-y-5">
        <span id="case-studies" class="sr-only" aria-hidden="true" />
        <div class="flex items-center justify-between gap-3">
          <h2 class="font-mono text-sm uppercase tracking-wider text-surface-muted">
            Featured projects
          </h2>
          <span class="hidden text-xs text-surface-muted sm:inline">
            open a project to inspect architecture
          </span>
        </div>

        <Suspense>
          <CaseStudies :projects="resume.projects" layout="grid" />
          <template #fallback>
            <div class="space-y-4" aria-hidden="true">
              <div v-for="n in 2" :key="n" class="h-56 animate-pulse rounded-2xl bg-surface-grid" />
            </div>
          </template>
        </Suspense>

        <div v-if="renderLivePlatform" class="min-w-0 print:hidden">
          <ResumeLivePlatformCard />
        </div>

        <div v-if="highlightedRepos.length" class="pt-4 print:hidden">
          <GitHubReposStrip :repos="highlightedRepos" :profile-url="githubProfileUrl" />
        </div>
      </section>

      <section
        v-if="showExperience"
        id="experience"
        class="scroll-mt-36 space-y-5 border-t border-surface-border pt-10"
      >
        <div class="grid grid-cols-1 gap-8 md:grid-cols-12">
          <div class="md:col-span-4">
            <h2 class="mb-2 font-mono text-sm uppercase tracking-wider text-surface-muted">
              Experience
            </h2>
            <p class="text-sm leading-relaxed text-surface-muted">
              Independent work started in 2017.
            </p>
          </div>
          <div class="md:col-span-8">
            <Suspense>
              <ExperienceList :experience="resume.experience" />
              <template #fallback>
                <div class="space-y-4" aria-hidden="true">
                  <div
                    v-for="n in 2"
                    :key="n"
                    class="h-36 animate-pulse rounded-lg bg-surface-grid"
                  />
                </div>
              </template>
            </Suspense>
          </div>
        </div>
      </section>

      <section
        v-if="showEducation"
        id="education"
        class="scroll-mt-36 space-y-5 border-t border-surface-border pt-10"
      >
        <h2 class="text-xl font-semibold tracking-tight text-surface-light">Education</h2>
        <EducationList :education="education" />
      </section>

      <section
        v-if="showCertifications"
        id="certifications"
        class="scroll-mt-36 space-y-4 border-t border-surface-border pt-10"
      >
        <h2 class="text-xl font-semibold tracking-tight text-surface-light">Certifications</h2>
        <ul class="m-0 list-none space-y-2.5 p-0">
          <li v-for="item in certifications" :key="item.name" class="text-sm text-surface-sage">
            <span class="font-semibold text-surface-light">{{ item.name }}</span>
            <span v-if="item.issuer" class="text-surface-muted"> — {{ item.issuer }}</span>
            <span v-if="item.period" class="font-mono text-xs text-surface-muted">
              ({{ item.period }})
            </span>
          </li>
        </ul>
      </section>

      <section
        v-if="showLanguages"
        id="languages"
        class="scroll-mt-36 space-y-4 border-t border-surface-border pt-10"
      >
        <h2 class="text-xl font-semibold tracking-tight text-surface-light">Languages</h2>
        <ul class="m-0 list-none space-y-2 p-0">
          <li v-for="item in languages" :key="item.language" class="text-sm text-surface-sage">
            <span class="font-medium text-surface-light">{{ item.language }}</span>
            <span v-if="item.proficiency" class="text-surface-muted">
              — {{ item.proficiency }}
            </span>
          </li>
        </ul>
      </section>

      <section
        v-if="showContacts"
        id="contact"
        class="scroll-mt-36 space-y-5 border-t border-surface-border pt-10"
      >
        <span id="contacts" class="sr-only" aria-hidden="true" />
        <div class="grid grid-cols-1 gap-4 md:grid-cols-12 md:items-baseline md:gap-8">
          <div class="md:col-span-4">
            <h2 class="font-mono text-sm uppercase tracking-wider text-surface-muted">
              Contact
            </h2>
          </div>
          <div class="space-y-4 md:col-span-8">
            <p class="text-xl font-semibold tracking-tight text-surface-light">
              ready to discuss a backend role?
            </p>
            <div class="flex flex-wrap items-center gap-2">
              <BaseButton
                v-if="!isResumeSurface"
                variant="hero"
                size="sm"
                :icon="false"
                class="print:hidden"
                @click="emit('open-inquiry')"
              >
                <PaperPlaneIcon class-name="size-4 shrink-0" />
                send inquiry
              </BaseButton>
              <ContactLinkChip v-if="emailContact" :link="emailContact" />
              <ContactLinkChip v-for="link in otherContactLinks" :key="link.id" :link="link" />
            </div>
          </div>
        </div>
      </section>
    </div>

    <FeedbackModal
      v-if="!isResumeSurface"
      :open="inquiryOpen"
      intent="inquiry"
      @close="emit('close-inquiry')"
    />
  </div>
</template>
