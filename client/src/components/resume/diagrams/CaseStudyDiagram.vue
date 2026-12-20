<script setup lang="ts">
import { computed } from "vue";

import CookieAuthDiagram from "@/components/resume/diagrams/CookieAuthDiagram.vue";
import FallbackFlowDiagram from "@/components/resume/diagrams/FallbackFlowDiagram.vue";
import SsrfFetchDiagram from "@/components/resume/diagrams/SsrfFetchDiagram.vue";
import { projectDiagramKind } from "@/constants/projectArt";
import type { Project } from "@/types";

const props = defineProps<{
  project: Project;
}>();

const diagramKind = computed(() => projectDiagramKind(props.project.slug));
</script>

<template>
  <div
    class="case-study-diagram aspect-[56/19] w-full overflow-hidden border-b border-surface-border bg-surface-grid"
  >
    <CookieAuthDiagram v-if="diagramKind === 'cookie-auth-csrf'" :title="project.name" />
    <SsrfFetchDiagram v-else-if="diagramKind === 'ssrf-safe-fetch'" :title="project.name" />
    <FallbackFlowDiagram v-else :project="project" />
  </div>
</template>
