<script setup lang="ts">
import { computed, useId } from "vue";

import type { Project } from "@/types";

const props = defineProps<{
  project: Project;
}>();

const titleId = useId();
const descId = useId();

const stackLabel = computed(
  () => props.project.tech.slice(0, 4).join(" · ") || "production system",
);
</script>

<template>
  <svg
    :data-arch-diagram="project.slug"
    viewBox="0 0 560 190"
    role="img"
    :aria-labelledby="`${titleId} ${descId}`"
    class="h-full w-full"
    xmlns="http://www.w3.org/2000/svg"
  >
    <title :id="titleId">{{ project.name }} architecture schematic</title>
    <desc :id="descId">
      Schematic overview of {{ project.name }} from problem through approach to verified result.
    </desc>

    <rect width="560" height="190" fill="var(--diagram-bg)" />

    <g
      stroke="var(--diagram-stroke)"
      stroke-width="1.5"
      fill="none"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <path d="M 166 84 H 208" />
      <path d="M 204 80 L 210 84 L 204 88" />
      <path d="M 350 84 H 392" />
      <path d="M 388 80 L 394 84 L 388 88" />
    </g>

    <text
      x="24"
      y="28"
      fill="var(--diagram-ink)"
      opacity="0.65"
      font-size="9"
      letter-spacing="1.2"
      font-family="var(--font-mono)"
    >
      SYSTEM FLOW
    </text>

    <!-- Problem -->
    <rect
      x="24"
      y="54"
      width="142"
      height="60"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="95"
      y="79"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="9.5"
      font-weight="600"
      font-family="var(--font-mono)"
    >
      01 PROBLEM
    </text>
    <text
      x="95"
      y="97"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Constraint &amp; risk
    </text>

    <!-- Approach -->
    <rect
      x="210"
      y="54"
      width="140"
      height="60"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-accent)"
      stroke-width="1.5"
    />
    <text
      x="280"
      y="79"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="9.5"
      font-weight="600"
      font-family="var(--font-mono)"
    >
      02 APPROACH
    </text>
    <text
      x="280"
      y="97"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Guarded service
    </text>

    <!-- Result -->
    <rect
      x="394"
      y="54"
      width="142"
      height="60"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="465"
      y="79"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="9.5"
      font-weight="600"
      font-family="var(--font-mono)"
    >
      03 RESULT
    </text>
    <text
      x="465"
      y="97"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Verified outcome
    </text>

    <!-- Stack bar -->
    <rect
      x="24"
      y="138"
      width="512"
      height="28"
      rx="6"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1"
    />
    <text
      x="280"
      y="156"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.82"
      font-size="9.5"
      font-family="var(--font-mono)"
    >
      {{ stackLabel }}
    </text>
  </svg>
</template>
