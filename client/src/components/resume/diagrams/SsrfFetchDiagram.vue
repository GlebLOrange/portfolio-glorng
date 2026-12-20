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
    data-arch-diagram="ssrf-safe-fetch"
    viewBox="0 0 560 190"
    role="img"
    :aria-labelledby="`${titleId} ${descId}`"
    class="h-full w-full"
    xmlns="http://www.w3.org/2000/svg"
  >
    <title :id="titleId">{{ title || "SSRF-safe outbound fetch architecture" }}</title>
    <desc :id="descId">
      Outbound URL resolution using off-loop DNS lookup, private CIDR blocking, pinned IP connection
      with preserved Host and TLS SNI, and redirect hop re-validation.
    </desc>

    <rect width="560" height="190" fill="var(--diagram-bg)" />

    <g
      stroke="var(--diagram-stroke)"
      stroke-width="1.5"
      fill="none"
      stroke-linecap="round"
      stroke-linejoin="round"
    >
      <path d="M 102 74 H 130" />
      <path d="M 126 70 L 132 74 L 126 78" />

      <path d="M 248 74 H 276" />
      <path d="M 272 70 L 278 74 L 272 78" />

      <path d="M 402 74 H 430" />
      <path d="M 426 70 L 432 74 L 426 78" />

      <!-- Block branch -->
      <path d="M 340 102 V 126" stroke="var(--diagram-accent)" stroke-dasharray="3 3" />
      <path d="M 336 122 L 340 128 L 344 122" stroke="var(--diagram-accent)" />

      <!-- Redirect loop back to DNS -->
      <path d="M 488 102 V 162 H 190 V 104" stroke-dasharray="3 3" />
      <path d="M 186 108 L 190 102 L 194 108" />
    </g>

    <!-- Outbound URL -->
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
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Target URL
    </text>
    <text
      x="60"
      y="87"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.7"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      http / https
    </text>

    <!-- Off-loop DNS -->
    <rect
      x="132"
      y="46"
      width="116"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="190"
      y="70"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Off-loop DNS
    </text>
    <text
      x="190"
      y="86"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.75"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      to_thread resolve
    </text>

    <!-- CIDR Check -->
    <rect
      x="278"
      y="46"
      width="124"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-accent)"
      stroke-width="1.5"
    />
    <text
      x="340"
      y="70"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Public IP Gate
    </text>
    <text
      x="340"
      y="86"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.75"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      deny RFC1918 / ::1
    </text>

    <!-- Blocked box -->
    <rect
      x="286"
      y="128"
      width="108"
      height="26"
      rx="6"
      fill="var(--diagram-node)"
      stroke="var(--diagram-accent)"
      stroke-width="1.25"
    />
    <text
      x="340"
      y="145"
      text-anchor="middle"
      fill="var(--diagram-accent)"
      font-size="9"
      font-weight="600"
      font-family="var(--font-mono)"
    >
      Fail-closed Block
    </text>

    <!-- Pinned IP + SNI -->
    <rect
      x="432"
      y="46"
      width="110"
      height="56"
      rx="8"
      fill="var(--diagram-node)"
      stroke="var(--diagram-stroke)"
      stroke-width="1.25"
    />
    <text
      x="487"
      y="70"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      font-size="10.5"
      font-weight="600"
      font-family="var(--font-sans)"
    >
      Pinned IP
    </text>
    <text
      x="487"
      y="86"
      text-anchor="middle"
      fill="var(--diagram-ink)"
      opacity="0.75"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      Host + TLS SNI
    </text>

    <text
      x="456"
      y="156"
      text-anchor="end"
      fill="var(--diagram-ink)"
      opacity="0.7"
      font-size="8.5"
      font-family="var(--font-mono)"
    >
      re-validate redirect hop
    </text>

    <text
      x="18"
      y="24"
      fill="var(--diagram-ink)"
      opacity="0.65"
      font-size="9"
      letter-spacing="1.2"
      font-family="var(--font-mono)"
    >
      OUTBOUND FETCH GUARD
    </text>
  </svg>
</template>
