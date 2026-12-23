<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from "vue";

import ResumeDocumentView from "@/components/resume/ResumeDocumentView.vue";
import LiveEcosystemCard from "@/components/tools/LiveEcosystemCard.vue";
import ErrorState from "@/components/ui/ErrorState.vue";
import { useCachedApi } from "@/composables/useCachedApi";
import { useResumeCvActions } from "@/composables/useResumeCvActions";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { captureClientError } from "@/instrument";
import type { PublicGitHubRepo, ResumeData } from "@/types";

/** ponytail: hide a one-card gallery — looks thin without a peer */
const MIN_GITHUB_STRIP_REPOS = 2;

const {
  data: resumeApi,
  loading: resumeLoading,
  fetch: fetchResume,
} = useCachedApi<ResumeData>("/resume");
const apiError = ref(false);
const {
  inquiryOpen,
  isDownloadingCv,
  showPrintFallback,
  downloadCv,
  printPage,
  openInquiry,
  closeInquiry,
} = useResumeCvActions();

/** Filled via GET /github/repos when /resume returned a cold-cache empty strip. */
const githubReposExtra = ref<PublicGitHubRepo[] | null>(null);
let cancelGithubIdle: (() => void) | null = null;

const resume = computed(() => resumeApi.value ?? RESUME_FALLBACK);
const githubProfileUrl = computed(() => resume.value.links.github);
const highlightedRepos = computed(() => {
  const fromResume = resume.value.github?.repos ?? [];
  const repos = fromResume.length > 0 ? fromResume : (githubReposExtra.value ?? []);
  const profileLogin = resume.value.github?.username?.toLowerCase() ?? "";
  const publicRepos = repos.filter((repo) => {
    if (repo.fork || repo.private) return false;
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
    captureClientError(err, { info: "resume.fetch_portfolio" });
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
    captureClientError(err, { info: "resume.fetch_github_repos" });
  }
}

let isUnmounted = false;

onMounted(() => {
  void loadResume().then(() => {
    if (isUnmounted) return;
    cancelGithubIdle = runWhenIdle(() => {
      if (isUnmounted) return;
      void loadGithubReposIfNeeded();
    });
  });
});

onUnmounted(() => {
  isUnmounted = true;
  cancelGithubIdle?.();
  cancelGithubIdle = null;
});
</script>

<template>
  <ResumeDocumentView
    mode="portfolio"
    :resume="resume"
    :loading="resumeLoading && !resumeApi"
    :inquiry-open="inquiryOpen"
    :is-downloading-cv="isDownloadingCv"
    :show-print-fallback="showPrintFallback"
    :highlighted-repos="highlightedRepos"
    :github-profile-url="githubProfileUrl"
    @open-inquiry="openInquiry"
    @close-inquiry="closeInquiry"
    @download="downloadCv"
    @print="printPage"
  >
    <template #banners>
      <div v-if="apiError" class="site-header-shell mx-auto w-full px-6 pt-4 print:hidden">
        <ErrorState
          compact
          message="Couldn’t load live resume data — showing cached portfolio."
          show-retry
          retry-label="Retry"
          @retry="loadResume"
        />
      </div>
      <div
        class="site-header-shell mx-auto flex w-full justify-end px-6 pt-2 empty:hidden print:hidden"
      >
        <LiveEcosystemCard compact />
      </div>
    </template>
  </ResumeDocumentView>
</template>
