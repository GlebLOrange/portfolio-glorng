<script setup lang="ts">
import { computed, useId } from "vue";

import type { Experience, ResumeData } from "@/types";

const props = defineProps<{
  resume: ResumeData;
  currentRole?: Experience | null;
}>();

const titleId = useId();
const descId = useId();

const role = computed(() => props.currentRole ?? props.resume.experience[0] ?? null);
</script>

<template>
  <aside
    class="cv-print-entry flex h-full flex-col justify-between rounded-lg border border-surface-border bg-surface-card p-5"
  >
    <div>
      <p class="font-mono text-xs font-semibold uppercase tracking-[0.16em] text-tertiary">
        Live system architecture
      </p>

      <div
        class="case-study-diagram mt-3 overflow-hidden rounded-lg border border-surface-border bg-surface-grid"
      >
        <svg
          data-arch-diagram="live-system-flow"
          viewBox="0 0 320 132"
          role="img"
          :aria-labelledby="`${titleId} ${descId}`"
          class="block h-auto w-full"
          xmlns="http://www.w3.org/2000/svg"
        >
          <title :id="titleId">Live platform request flow</title>
          <desc :id="descId">
            Browser connects through Nginx reverse proxy to FastAPI with RBAC and CSRF checks,
            backed by Redis, background workers, and MongoDB.
          </desc>

          <rect width="320" height="132" fill="var(--diagram-bg)" />

          <g
            stroke="var(--diagram-stroke)"
            stroke-width="1.25"
            fill="none"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M 104 34 H 126" />
            <path d="M 122 30 L 128 34 L 122 38" />

            <path d="M 218 34 H 240" />
            <path d="M 236 30 L 242 34 L 236 38" />

            <path d="M 276 50 V 74 H 160 V 82" />
            <path d="M 156 78 L 160 84 L 164 78" />
          </g>

          <rect
            x="16"
            y="18"
            width="88"
            height="32"
            rx="6"
            fill="var(--diagram-node)"
            stroke="var(--diagram-stroke)"
          />
          <text
            x="60"
            y="38"
            text-anchor="middle"
            fill="var(--diagram-ink)"
            font-size="10"
            font-weight="600"
            font-family="var(--font-mono)"
          >
            Browser
          </text>

          <rect
            x="128"
            y="18"
            width="90"
            height="32"
            rx="6"
            fill="var(--diagram-node)"
            stroke="var(--diagram-stroke)"
          />
          <text
            x="173"
            y="38"
            text-anchor="middle"
            fill="var(--diagram-ink)"
            font-size="10"
            font-weight="600"
            font-family="var(--font-mono)"
          >
            Nginx
          </text>

          <rect
            x="242"
            y="18"
            width="64"
            height="32"
            rx="6"
            fill="var(--diagram-node)"
            stroke="var(--diagram-accent)"
            stroke-width="1.5"
          />
          <text
            x="274"
            y="38"
            text-anchor="middle"
            fill="var(--diagram-accent)"
            font-size="9.5"
            font-weight="600"
            font-family="var(--font-mono)"
          >
            FastAPI
          </text>

          <rect
            x="30"
            y="84"
            width="260"
            height="30"
            rx="6"
            fill="var(--diagram-node)"
            stroke="var(--diagram-stroke)"
          />
          <text
            x="160"
            y="103"
            text-anchor="middle"
            fill="var(--diagram-ink)"
            opacity="0.85"
            font-size="9.5"
            font-family="var(--font-mono)"
          >
            RBAC · CSRF · Redis · Workers · MongoDB
          </text>
        </svg>
      </div>
    </div>

    <div class="mt-5 border-t border-surface-border pt-4">
      <div class="flex items-start gap-2.5">
        <span
          class="mt-1.5 inline-block size-2.5 shrink-0 rounded-full bg-status-success"
          aria-hidden="true"
        />
        <div class="min-w-0">
          <p class="text-sm font-semibold text-surface-light">
            {{ resume.availability || "Open to full-time / contract" }}
          </p>
          <p class="mt-0.5 text-xs text-surface-muted">
            <template v-if="resume.location">{{ resume.location }} · </template>EU timezone · reply
            within 24h
          </p>
        </div>
      </div>

      <p v-if="role" class="mt-3 font-mono text-xs text-surface-muted">
        {{ role.role }} · {{ role.company }} · {{ role.period }}
      </p>
    </div>
  </aside>
</template>
