<script setup lang="ts">
import { computed, defineAsyncComponent } from "vue";

import ContactLinkChip from "@/components/contact/ContactLinkChip.vue";
import FeedbackModal from "@/components/feedback/FeedbackModal.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import EducationList from "@/components/resume/EducationList.vue";
import GitHubReposStrip from "@/components/resume/GitHubReposStrip.vue";
import PortfolioGlance from "@/components/resume/PortfolioGlance.vue";
import ResumeAnchorBar from "@/components/resume/ResumeAnchorBar.vue";
import ResumeHero from "@/components/resume/ResumeHero.vue";
import ResumeLivePlatformCard from "@/components/resume/ResumeLivePlatformCard.vue";
import SkillsGrid from "@/components/resume/SkillsGrid.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import { Card } from "@/components/ui/card";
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
    downloadLabel: "Download PDF",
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
const showGlance = computed(() => props.mode === "portfolio");
const showProjects = computed(() => props.resume.projects.length > 0);
const showExperience = computed(() => props.resume.experience.length > 0);
const showEducation = computed(() => education.value.length > 0);
const showCertifications = computed(() => certifications.value.length > 0);
const showLanguages = computed(() => languages.value.length > 0);
const showContacts = computed(() => contactLinks.value.length > 0);
const showOverview = computed(() => showAbout.value || showSkills.value || showGlance.value);
const renderLivePlatform = computed(
  () => !isResumeSurface && props.showLivePlatform && props.mode === "portfolio",
);

const overviewGridClass = computed(() => {
  const count = Number(showAbout.value) + Number(showSkills.value) + Number(showGlance.value);
  if (count >= 3) {
    return "grid-cols-1 md:grid-cols-2 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)_minmax(0,0.85fr)]";
  }
  if (count === 2) {
    return "grid-cols-1 md:grid-cols-[minmax(0,1fr)_minmax(0,1.35fr)]";
  }
  return "grid-cols-1";
});

const sectionLinks = computed(() => {
  if (props.mode === "portfolio") return [];
  return PORTFOLIO_SECTION_LINKS.filter((link) => {
    if (link.href === "#about") return showOverview.value;
    if (link.href === "#case-studies") return showProjects.value;
    if (link.href === "#experience") return showExperience.value;
    if (link.href === "#skills") return showSkills.value;
    if (link.href === "#education") return showEducation.value;
    if (link.href === "#contacts") return showContacts.value;
    return true;
  });
});
</script>

<template>
  <div
    class="portfolio-cv bg-page text-surface-light"
    :class="mode === 'portfolio' ? 'portfolio-cv--m3' : ''"
    data-surface="editorial"
    :aria-busy="loading"
  >
    <slot name="banners" />

    <div
      :class="
        mode === 'portfolio'
          ? 'portfolio-m3-shell'
          : 'mx-auto max-w-5xl space-y-12 px-6 pb-16'
      "
    >
      <div>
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
      </div>

      <section v-if="showOverview" id="about" class="scroll-mt-24">
        <div
          class="grid items-stretch gap-5"
          :class="mode === 'portfolio' ? 'portfolio-m3-overview' : overviewGridClass"
        >
          <Card
            v-if="showAbout"
            surface="card"
            padding="compact"
            bordered
            class="cv-print-entry flex h-full min-w-0 flex-col gap-3"
            :class="mode === 'portfolio' ? 'portfolio-m3-about' : ''"
          >
            <h2 class="text-base font-semibold text-surface-light">About</h2>
            <p v-if="resume.bio" class="text-sm leading-relaxed text-surface-sage">
              {{ resume.bio }}
            </p>
            <aside
              v-if="resume.hiring_note"
              class="mt-auto rounded-lg border border-surface-border bg-surface-grid p-3 text-xs leading-relaxed text-surface-sage"
            >
              <p class="mb-1 font-mono font-semibold uppercase tracking-[0.14em] text-tertiary">
                For recruiters
              </p>
              {{ resume.hiring_note }}
            </aside>
          </Card>

          <div
            v-if="showSkills"
            id="skills"
            class="min-w-0 scroll-mt-24"
            :class="
              mode === 'portfolio'
                ? 'portfolio-m3-skills'
                : showAbout && showGlance
                  ? 'md:order-3 md:col-span-2 lg:order-2 lg:col-span-1'
                  : ''
            "
          >
            <SkillsGrid :skills="resume.skills" :layout="mode === 'portfolio' ? 'grid' : 'list'" />
          </div>

          <div
            v-if="showGlance"
            class="min-w-0"
            :class="
              mode === 'portfolio'
                ? 'portfolio-m3-glance'
                : showAbout && showSkills
                  ? 'md:order-2 lg:order-3'
                  : ''
            "
          >
            <PortfolioGlance :resume="resume" />
          </div>
        </div>
      </section>

      <section v-if="showProjects" id="case-studies" class="scroll-mt-24 space-y-5">
        <div>
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-tertiary">
            Engineering proof
          </p>
          <h2 class="mt-1 text-xl font-bold tracking-tight text-surface-light">
            {{ renderLivePlatform ? "Case studies & live platform" : "Case studies" }}
          </h2>
        </div>

        <div
          class="grid gap-5"
          :class="renderLivePlatform ? 'lg:grid-cols-[minmax(0,1.45fr)_minmax(0,1fr)]' : ''"
        >
          <Suspense>
            <CaseStudies
              :projects="resume.projects"
              :layout="renderLivePlatform ? 'stack' : 'grid'"
            />
            <template #fallback>
              <div class="space-y-4" aria-hidden="true">
                <div v-for="n in 2" :key="n" class="h-56 animate-pulse rounded-lg bg-surface-grid" />
              </div>
            </template>
          </Suspense>

          <div v-if="renderLivePlatform" class="min-w-0 print:hidden">
            <ResumeLivePlatformCard />
          </div>
        </div>

        <div v-if="highlightedRepos.length" class="pt-4 print:hidden">
          <GitHubReposStrip :repos="highlightedRepos" :profile-url="githubProfileUrl" />
        </div>
      </section>

      <section
        v-if="showExperience"
        id="experience"
        class="scroll-mt-24 space-y-5 border-t border-surface-border pt-10"
      >
        <div>
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-tertiary">
            Track record
          </p>
          <h2 class="mt-1 text-xl font-bold tracking-tight text-surface-light">Experience</h2>
          <p class="mt-1 text-sm text-surface-muted">Independent work started in 2017.</p>
        </div>

        <Suspense>
          <ExperienceList :experience="resume.experience" />
          <template #fallback>
            <div class="space-y-4" aria-hidden="true">
              <div v-for="n in 2" :key="n" class="h-36 animate-pulse rounded-lg bg-surface-grid" />
            </div>
          </template>
        </Suspense>
      </section>

      <section
        v-if="showEducation"
        id="education"
        class="scroll-mt-24 space-y-5 border-t border-surface-border pt-10"
      >
        <div>
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-tertiary">
            Background
          </p>
          <h2 class="mt-1 text-xl font-bold tracking-tight text-surface-light">Education</h2>
        </div>
        <EducationList :education="education" />
      </section>

      <section
        v-if="showCertifications"
        id="certifications"
        class="scroll-mt-24 space-y-4 border-t border-surface-border pt-10"
      >
        <h2 class="text-xl font-bold tracking-tight text-surface-light">Certifications</h2>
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
        class="scroll-mt-24 space-y-4 border-t border-surface-border pt-10"
      >
        <h2 class="text-xl font-bold tracking-tight text-surface-light">Languages</h2>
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
        id="contacts"
        class="scroll-mt-24 space-y-5 border-t border-surface-border pt-10"
      >
        <div>
          <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-tertiary">
            Contacts
          </p>
          <h2 class="mt-1 text-xl font-bold tracking-tight text-surface-light">
            Ready to discuss a backend or full-stack role?
          </h2>
        </div>

        <div class="flex flex-wrap items-center gap-3">
          <BaseButton
            variant="hero"
            :icon="false"
            class="print:hidden"
            @click="emit('open-inquiry')"
          >
            <PaperPlaneIcon class-name="size-4 shrink-0" />
            Send inquiry
          </BaseButton>
          <ContactLinkChip v-if="emailContact" :link="emailContact" />
          <ContactLinkChip v-for="link in otherContactLinks" :key="link.id" :link="link" />
        </div>
      </section>
    </div>

    <FeedbackModal :open="inquiryOpen" intent="inquiry" @close="emit('close-inquiry')" />
  </div>
</template>
