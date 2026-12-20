<script setup lang="ts">
import { useId } from "vue";

defineProps<{
  title?: string;
}>();

const titleId = useId();
const descId = useId();
</script>

<template>
  <svg
    data-arch-diagram="cookie-auth-csrf"
    viewBox="0 0 560 190"
    role="img"
    :aria-labelledby="`${titleId} ${descId}`"
    class="h-full w-full"
    xmlns="http://www.w3.org/2000/svg"
  >
    <title :id="titleId">{{ title || "Cookie auth and CSRF middleware architecture" }}</title>
    <desc :id="descId">
      Request flow from Vue SPA through Origin and CSRF middleware, branching to 403 for bad origins
      and Bearer bypass for API clients, into HttpOnly cookie and capability RBAC, and finally Redis
      fail-closed rate limiting.
    </desc>

    <rect width="560" height="190" fill="var(--diagram-bg)" />

    <g
      stroke="var(--diagram-stroke)"
      stroke-width="1.5"
      fill="none"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <!-- Main happy-path lines -->
      <path d="M 102 74 H 134" />
      <path d="M 130 70 L 136 74 L 130 78" />

      <path d="M 262 74 H 294" />
      <path d="M 290 70 L 296 74 L 290 78" />

      <path d="M 422 74 H 450" />
      <path d="M 446 70 L 452 74 L 446 78" />

      <!-- Reject branch (dashed) -->
      <path d="M 198 102 V 126" stroke="var(--diagram-accent)" stroke-dasharray="3 3" />
      <path d="M 194 122 L 198 128 L 202 122" stroke="var(--diagram-accent)" />

      <!-- Bearer bypass branch -->
      <path d="M 102 146 H 358 V 104" stroke-dasharray="3 3" />
      <path d="M 354 108 L 358 102 L 362 108" />
    </g>

    <!-- Vue SPA node -->
    <rect
      x="18"
      y="46"
      width="84"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="60"
      y="71"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="11"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Vue SPA
    </text>
    <text
      x="60"
      y="87"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.7"
      font-size="9"
      font-family="var(--font-mono)"
    >
      credentials
    </text>

    <!-- Origin / CSRF node -->
    <rect
      x="136"
      y="46"
      width="126"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-accent)"
      stroke-width="1.5"
    />
    <text
      x="199"
      y="70"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Origin / CSRF
    </text>
    <text
      x="199"
      y="86"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.75"
      font-size="9"
      font-family="var(--font-mono)"
    >
      allowlist check
    </text>

    <!-- Reject 403 pill -->
    <rect
      x="146"
      y="130"
      width="104"
      height="32"
      rx="6"
      fill="var(--diagram-node)"
      stroke="var(--diagram-accent)"
      stroke-width="1.25"
    />
    <text
      x="198"
      y="150"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="9.5"
      font-weight="600"
      font-family="var(--font-mono)"
    >
      Bad Origin → 403
    </text>

    <!-- Bearer API client node -->
    <rect
      x="18"
      y="130"
      width="84"
      height="32"
      rx="6"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="60"
      y="150"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="9.5"
      font-family="var(--font-mono)"
    >
      Bearer API
    </text>
    <text
      x="306"
      y="141"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.7"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      bypass CSRF
    </text>

    <!-- HttpOnly Cookie + RBAC node -->
    <rect
      x="296"
      y="46"
      width="126"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="359"
      y="70"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      HttpOnly Cookie
    </text>
    <text
      x="359"
      y="86"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.75"
      font-size="9"
      font-family="var(--font-mono)"
    >
      + Capability RBAC
    </text>

    <!-- Redis Rate Limit node -->
    <rect
      x="452"
      y="46"
      width="90"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="497"
      y="70"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Redis
    </text>
    <text
      x="497"
      y="86"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.75"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      fail-closed RL
    </text>

    <!-- Diagram eyebrow -->
    <text
      x="18"
      y="24"
      fill="var(--diagram-ink)"
      opacity="0.65"
      font-size="9"
      letter-spacing="1.2"
      font-family="var(--font-mono)"
    >
      REQUEST SECURITY FLOW
    </text>
  </svg>
</template>
