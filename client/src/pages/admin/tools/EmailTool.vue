<script setup lang="ts">
import { computed } from "vue";

import PageShell from "@/components/layout/PageShell.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import EmailPanel from "@/components/tools/EmailPanel.vue";
import ItemCard from "@/components/tools/ItemCard.vue";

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
  <PageShell
    title="send email"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'send email' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ItemCard size="lg">
        <EmailPanel :feedback-id="initialFeedbackId" />
      </ItemCard>
    </ToolLayout>
  </PageShell>
</template>
