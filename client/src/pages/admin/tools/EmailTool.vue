<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import PageShell from "@/components/layout/PageShell.vue";
import ToolCard from "@/components/layout/ToolCard.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseTextarea from "@/components/ui/BaseTextarea.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { consumeEmailDraft } from "@/utils/emailDraft";
import { sanitizeEmailHtml } from "@/utils/sanitizeEmailHtml";

const SUBJECT_MAX = 255;
const BODY_MAX = 5000;

interface EmailEnvelope {
  from_address: string;
  reply_to: string;
}

interface EmailPreviewResponse {
  html: string;
  from_address: string;
  reply_to: string;
  to: string;
}

const to = ref("");
const subject = ref("");
const body = ref("");
const previewHtml = ref("");
const previewEnvelope = ref<Pick<EmailPreviewResponse, "from_address" | "reply_to" | "to"> | null>(
  null,
);
const envelope = ref<EmailEnvelope | null>(null);
const { loading: sending, run: runSend } = useApiAction();
const { loading: previewing, run: runPreview } = useApiAction();

onMounted(() => {
  const draft = consumeEmailDraft();
  if (draft) {
    to.value = draft.to;
    subject.value = draft.subject;
    body.value = draft.body;
  }
  void loadEnvelope();
});

const canSend = computed(() => to.value.trim() && subject.value.trim() && body.value.trim());
const canPreview = computed(() => subject.value.trim() && body.value.trim());

const subjectHint = computed(() => `${subject.value.length}/${SUBJECT_MAX}`);
const bodyHint = computed(() => `${body.value.length}/${BODY_MAX}`);

const senderContext = computed(() => {
  if (!envelope.value) return "loading envelope…";
  return `from ${envelope.value.from_address} · reply-to ${envelope.value.reply_to}`;
});

const sanitizedPreviewHtml = computed(() =>
  previewHtml.value ? sanitizeEmailHtml(previewHtml.value) : "",
);

async function loadEnvelope(): Promise<void> {
  try {
    const { data } = await api.get<EmailEnvelope>("/tools/email/envelope");
    envelope.value = data;
  } catch {
    envelope.value = null;
  }
}

async function send(): Promise<void> {
  if (!canSend.value) return;
  const ok = await runSend(
    async () => {
      await api.post("/tools/email/send", {
        to: to.value,
        subject: subject.value,
        body: body.value,
      });
      return true;
    },
    { successMessage: "Email sent", errorMessage: "Failed to send email" },
  );
  if (!ok) return;
  to.value = "";
  subject.value = "";
  body.value = "";
  previewHtml.value = "";
  previewEnvelope.value = null;
}

async function preview(): Promise<void> {
  if (!canPreview.value) return;
  const data = await runPreview(
    async () => {
      const response = await api.post<EmailPreviewResponse>("/tools/email/preview", {
        to: to.value || "preview@example.com",
        subject: subject.value,
        body: body.value,
      });
      return response.data;
    },
    { errorMessage: "Failed to generate preview", logErrors: false },
  );
  if (!data) return;
  previewHtml.value = data.html;
  previewEnvelope.value = {
    from_address: data.from_address,
    reply_to: data.reply_to,
    to: data.to,
  };
}
</script>

<template>
  <PageShell
    title="send email"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'send email' }]"
    back-to="/tools"
    body-width="column"
  >
    <ToolLayout>
      <ToolCard align="stretch">
        <form class="flex w-full min-w-0 flex-col gap-3" @submit.prevent="send">
          <p class="text-xs text-surface-mid" role="note">
            {{ senderContext }}
          </p>

          <BaseInput
            id="email-to"
            v-model="to"
            type="email"
            label="to"
            label-align="start"
            tip="name@example.com"
            autocomplete="email"
            spellcheck="false"
            class="w-full"
          />

          <div class="w-full min-w-0 space-y-1">
            <BaseInput
              id="email-subject"
              v-model="subject"
              label="subject"
              label-align="start"
              tip="one-line subject"
              :maxlength="SUBJECT_MAX"
              autocomplete="off"
              class="w-full"
            />
            <p class="text-xs text-surface-mid" aria-live="polite">{{ subjectHint }}</p>
          </div>

          <div class="w-full min-w-0 space-y-1">
            <BaseTextarea
              id="email-body"
              v-model="body"
              :rows="6"
              label="message"
              label-align="start"
              tip="write your message"
              :maxlength="BODY_MAX"
              autocomplete="off"
              class="w-full"
            />
            <p class="text-xs text-surface-mid" aria-live="polite">{{ bodyHint }}</p>
          </div>

          <div class="flex w-full min-w-0 flex-wrap items-center justify-center gap-2 pt-2">
            <BaseButton
              variant="secondary"
              type="button"
              :icon="false"
              class="shrink-0"
              :disabled="!canPreview || previewing"
              @click="preview"
            >
              <EyeIcon class-name="size-4 shrink-0" />
              {{ previewing ? "previewing…" : "preview" }}
            </BaseButton>
            <BaseButton
              variant="primary"
              type="submit"
              :icon="false"
              class="shrink-0"
              :disabled="!canSend || sending"
            >
              <span class="inline-grid justify-items-center">
                <span class="invisible col-start-1 row-start-1" aria-hidden="true">sending…</span>
                <span class="col-start-1 row-start-1">
                  {{ sending ? "sending…" : "send" }}
                </span>
              </span>
            </BaseButton>
          </div>
        </form>
      </ToolCard>

      <div
        v-if="previewHtml && previewEnvelope"
        class="w-full min-w-0 space-y-2"
        role="status"
        aria-live="polite"
      >
        <h3 class="text-sm text-surface-mid">preview</h3>
        <dl class="grid gap-1 text-xs text-surface-mid">
          <div class="flex min-w-0 flex-wrap gap-x-2">
            <dt class="shrink-0">from</dt>
            <dd class="min-w-0 break-all">{{ previewEnvelope.from_address }}</dd>
          </div>
          <div class="flex min-w-0 flex-wrap gap-x-2">
            <dt class="shrink-0">reply-to</dt>
            <dd class="min-w-0 break-all">{{ previewEnvelope.reply_to }}</dd>
          </div>
          <div class="flex min-w-0 flex-wrap gap-x-2">
            <dt class="shrink-0">to</dt>
            <dd class="min-w-0 break-all">{{ previewEnvelope.to }}</dd>
          </div>
        </dl>
        <!-- eslint-disable vue/no-v-html -- preview HTML is sanitized with DOMPurify -->
        <div
          class="overflow-hidden rounded-lg border border-surface-border"
          v-html="sanitizedPreviewHtml"
        />
        <!-- eslint-enable vue/no-v-html -->
      </div>
    </ToolLayout>
  </PageShell>
</template>
