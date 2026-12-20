<script setup lang="ts">
import { computed, onMounted, ref, watch } from "vue";
import { RouterLink, useRoute } from "vue-router";

import ResumeDocumentView from "@/components/resume/ResumeDocumentView.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import { api } from "@/composables/useApi";
import { useClipboard } from "@/composables/useClipboard";
import { useResumeCvActions } from "@/composables/useResumeCvActions";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { captureClientError } from "@/instrument";
import type { ResumeData, ResumeProfileSelection } from "@/types";
import { applyPageSeo } from "@/utils/pageSeo";
import { createLatestGuard } from "@/utils/latestGuard";
import {
  appliedShareSelection,
  buildShareProfilePath,
  formatShareCutNote,
  hasShareFilters,
  parseShareCsv,
  profileSeoTitle,
  type ShareProfileSelection,
} from "@/utils/resumeShare";

const route = useRoute();
const loading = ref(true);
const apiError = ref(false);
const selection = ref<ResumeProfileSelection | null>(null);
const { copy, copied } = useClipboard();
const {
  inquiryOpen,
  isDownloadingCv,
  showPrintFallback,
  downloadCv,
  printPage,
  openInquiry,
  closeInquiry,
} = useResumeCvActions();

const resume = computed<ResumeData>(() => selection.value?.resume ?? RESUME_FALLBACK);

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

const profileGuard = createLatestGuard();

async function loadProfile(): Promise<void> {
  const token = profileGuard.next();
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
    if (!profileGuard.isCurrent(token)) return;
    selection.value = data;
    applyProfileSeo(data.resume);
  } catch (err) {
    if (!profileGuard.isCurrent(token)) return;
    captureClientError(err, { info: "resume.fetch_profile" });
    apiError.value = true;
    selection.value = {
      resume: RESUME_FALLBACK,
      ignored_skills: [],
      ignored_projects: [],
      ignored_sections: [],
    };
    applyProfileSeo(RESUME_FALLBACK);
  } finally {
    if (profileGuard.isCurrent(token)) {
      loading.value = false;
    }
  }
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
  <ResumeDocumentView
    mode="profile"
    :resume="resume"
    :loading="loading"
    :inquiry-open="inquiryOpen"
    :is-downloading-cv="isDownloadingCv"
    :show-print-fallback="showPrintFallback"
    :download-label="downloadLabel"
    :show-live-platform="false"
    @open-inquiry="openInquiry"
    @close-inquiry="closeInquiry"
    @download="downloadCv"
    @print="printPage"
  >
    <template #banners>
      <div v-if="apiError" class="mx-auto max-w-5xl px-6 pt-4 print:hidden">
        <ErrorState
          compact
          message="Couldn’t load this profile — showing cached resume."
          show-retry
          retry-label="Retry"
          @retry="loadProfile"
        />
      </div>

      <div v-if="cutNote" class="mx-auto max-w-5xl px-6 pt-4 print:hidden" role="status">
        <div
          class="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-surface-border bg-surface-card px-4 py-2.5"
        >
          <p class="text-meta min-w-0 flex-1">
            Shared cut · {{ cutNote }}
            <RouterLink to="/" class="text-link ml-2 font-medium">View full portfolio</RouterLink>
          </p>
          <BaseButton variant="outline" size="sm" :icon="false" @click="copyShareLink">
            {{ copied ? "Copied" : "Copy link" }}
          </BaseButton>
        </div>
      </div>

      <div v-if="ignoredNote" class="mx-auto max-w-5xl px-6 pt-4 print:hidden" role="status">
        <p class="text-meta rounded-lg border border-surface-border bg-surface-card px-4 py-2.5">
          Some share filters were ignored ({{ ignoredNote }}).
        </p>
      </div>
    </template>
  </ResumeDocumentView>
</template>
