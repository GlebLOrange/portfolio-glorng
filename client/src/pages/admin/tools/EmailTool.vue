<script setup lang="ts">
import { computed } from "vue";

import ToolPageWrapper from "@/components/layout/ToolPageWrapper.vue";
import EmailPanel from "@/components/tools/EmailPanel.vue";

function parseFeedbackIdFromLocation(): number | null {
  if (typeof window === "undefined") return null;
  const raw = new URLSearchParams(window.location.search).get("feedback_id");
  if (!raw || !/^\d+$/.test(raw)) return null;
  const id = Number(raw);
  return Number.isSafeInteger(id) && id > 0 ? id : null;
}

const initialFeedbackId = computed(() => parseFeedbackIdFromLocation());
</script>

<template>
  <ToolPageWrapper
    title="send email"
    slug="email"
    description="Compose and send transactional email directly from the server."
    width="lg"
  >
    <EmailPanel :feedback-id="initialFeedbackId" />
  </ToolPageWrapper>
</template>
