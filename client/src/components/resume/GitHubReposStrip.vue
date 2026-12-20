<script setup lang="ts">
import ExternalLinkIcon from "@/components/icons/ExternalLinkIcon.vue";
import { Card } from "@/components/ui/card";
import type { PublicGitHubRepo } from "@/types";

defineProps<{
  repos: PublicGitHubRepo[];
  profileUrl?: string;
}>();
</script>

<template>
  <div v-if="repos.length" class="space-y-3">
    <div class="flex flex-wrap items-baseline justify-between gap-2">
      <p class="font-mono text-xs font-semibold uppercase tracking-[0.14em] text-surface-muted">
        Engineering highlights from GitHub
      </p>
      <a
        v-if="profileUrl"
        :href="profileUrl"
        target="_blank"
        rel="noopener noreferrer"
        class="text-link inline-flex min-h-11 items-center gap-1 text-sm font-medium"
      >
        View profile
        <ExternalLinkIcon class-name="size-3.5 shrink-0" />
        <span class="sr-only">(opens in new tab)</span>
      </a>
    </div>
    <div class="grid grid-cols-1 gap-3 sm:grid-cols-2">
      <Card
        v-for="repo in repos"
        :key="repo.full_name"
        as="a"
        :href="repo.html_url"
        target="_blank"
        rel="noopener noreferrer"
        surface="card"
        padding="compact"
        bordered
        hoverable
      >
        <h3 class="card-title text-base">
          {{ repo.name }}
          <span class="sr-only">(opens in new tab)</span>
        </h3>
        <p class="mt-1.5 text-sm leading-relaxed text-surface-sage">
          {{ repo.description || "No description provided." }}
        </p>
        <p class="mt-3 font-mono text-xs text-surface-muted">
          <span v-if="repo.language">{{ repo.language }} · </span>
          {{ repo.stargazers_count }} stars
        </p>
      </Card>
    </div>
  </div>
</template>
