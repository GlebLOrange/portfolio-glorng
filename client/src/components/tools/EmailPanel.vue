<script setup lang="ts">
import { computed, onMounted, ref } from "vue";

import CloseIcon from "@/components/icons/CloseIcon.vue";
import EyeIcon from "@/components/icons/EyeIcon.vue";
import PaperPlaneIcon from "@/components/icons/PaperPlaneIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseTextarea from "@/components/ui/BaseTextarea.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { EMAIL_FORMAT_HINT, isValidEmail } from "@/constants/contactMeta";
import { FOCUS_RING_DEFAULT } from "@/constants/httpStatusColors";
import {
  buildFeedbackReplyDraft,
  consumeEmailDraft,
  type FeedbackReplySource,
} from "@/utils/emailDraft";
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

interface FeedbackDetail extends FeedbackReplySource {
  id: number;
}

const props = withDefaults(
  defineProps<{
    /** Optional feedback ID from notification links (?feedback_id=N) to preload a reply draft. */
    feedbackId?: number | null;
  }>(),
  { feedbackId: null },
);

const to = ref("");
const subject = ref("");
const body = ref("");
const previewHtml = ref("");
const previewEnvelope = ref<Pick<EmailPreviewResponse, "from_address" | "reply_to" | "to"> | null>(
  null,
);
const envelope = ref<EmailEnvelope | null>(null);
const preloadedSource = ref<string | null>(null);
const { loading: sending, run: runSend } = useApiAction();
const { loading: previewing, run: runPreview } = useApiAction();
const { loading: loadingDraft, run: runLoadDraft } = useApiAction();

async function preloadFromFeedback(id: number): Promise<void> {
  const item = await runLoadDraft(
    async () => {
      const response = await api.get<FeedbackDetail>(`/feedback/${id}`);
      return response.data;
    },
    { errorMessage: "Could not preload review reply draft", logErrors: false },
  );
  if (!item) return;
  const draft = buildFeedbackReplyDraft(item);
  to.value = draft.to;
  subject.value = draft.subject;
  body.value = draft.body;
  preloadedSource.value = `review #${item.id}`;
}

onMounted(() => {
  const draft = consumeEmailDraft();
  if (draft) {
    to.value = draft.to;
    subject.value = draft.subject;
    body.value = draft.body;
    preloadedSource.value = "feedback reply";
  } else if (props.feedbackId) {
    void preloadFromFeedback(props.feedbackId);
  }
  void loadEnvelope();
});

const toTone = computed<"error" | "success" | undefined>(() => {
  if (!to.value.trim()) return undefined;
  return isValidEmail(to.value) ? "success" : "error";
});

const toError = computed(() => (toTone.value === "error" ? EMAIL_FORMAT_HINT : undefined));

const canSend = computed(
  () => isValidEmail(to.value) && subject.value.trim().length > 0 && body.value.trim().length > 0,
);
const canPreview = computed(() => subject.value.trim().length > 0 && body.value.trim().length > 0);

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

function clearComposer(): void {
  to.value = "";
  subject.value = "";
  body.value = "";
  previewHtml.value = "";
  previewEnvelope.value = null;
  preloadedSource.value = null;
}

function dismissPreview(): void {
  previewHtml.value = "";
  previewEnvelope.value = null;
}

async function send(): Promise<void> {
  if (sending.value || !canSend.value) return;
  const ok = await runSend(
    async () => {
      await api.post("/tools/email/send", {
        to: to.value.trim(),
        subject: subject.value.trim(),
        body: body.value.trim(),
      });
      return true;
    },
    { successMessage: "Email sent", errorMessage: "Failed to send email" },
  );
  if (!ok) return;
  clearComposer();
}

async function preview(): Promise<void> {
  if (previewing.value || !canPreview.value) return;
  const data = await runPreview(
    async () => {
      const response = await api.post<EmailPreviewResponse>("/tools/email/preview", {
        to: isValidEmail(to.value) ? to.value.trim() : "preview@example.com",
        subject: subject.value.trim(),
        body: body.value.trim(),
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
  <div class="flex w-full min-w-0 flex-col gap-4">
    <div
      class="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-surface-grid px-3 py-2 text-xs text-surface-mid"
      role="note"
    >
      <span class="min-w-0 break-all">{{ senderContext }}</span>
      <span v-if="loadingDraft" class="font-data text-surface-muted">preloading draft…</span>
      <div v-else-if="preloadedSource" class="flex items-center gap-2">
        <span class="font-data text-surface-light">preloaded: {{ preloadedSource }}</span>
        <button
          type="button"
          class="rounded px-1.5 py-0.5 text-xs text-surface-muted underline-offset-2 outline-none hover:text-surface-light hover:underline focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
          @click="clearComposer"
        >
          clear
        </button>
      </div>
    </div>

    <form class="flex w-full min-w-0 flex-col gap-3.5" @submit.prevent="send">
      <BaseInput
        id="email-to"
        v-model="to"
        type="email"
        label="to"
        tip="name@example.com"
        autocomplete="email"
        spellcheck="false"
        :tone="toTone"
        :error="toError"
        class="w-full"
      />

      <div class="w-full min-w-0 space-y-1">
        <BaseInput
          id="email-subject"
          v-model="subject"
          label="subject"
          tip="one-line subject"
          :maxlength="SUBJECT_MAX"
          autocomplete="off"
          class="w-full"
        />
        <p class="text-xs text-surface-muted" aria-live="polite">{{ subjectHint }}</p>
      </div>

      <div class="w-full min-w-0 space-y-1">
        <BaseTextarea
          id="email-body"
          v-model="body"
          :rows="6"
          label="message"
          tip="write your message"
          :maxlength="BODY_MAX"
          autocomplete="off"
          class="w-full"
        />
        <p class="text-xs text-surface-muted" aria-live="polite">{{ bodyHint }}</p>
      </div>

      <div class="flex w-full min-w-0 flex-wrap items-center justify-end gap-2 pt-1">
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
          <PaperPlaneIcon class-name="size-4 shrink-0" />
          <span class="inline-grid justify-items-center">
            <span class="invisible col-start-1 row-start-1" aria-hidden="true">sending…</span>
            <span class="col-start-1 row-start-1">
              {{ sending ? "sending…" : "send" }}
            </span>
          </span>
        </BaseButton>
      </div>
    </form>

    <div
      v-if="previewHtml && previewEnvelope"
      class="w-full min-w-0 space-y-2.5 border-t border-surface-border pt-4"
      role="status"
      aria-live="polite"
    >
      <div class="flex items-center justify-between gap-2">
        <h3 class="m-0 text-sm font-semibold text-surface-light">preview</h3>
        <button
          type="button"
          class="grid size-9 place-items-center rounded-md text-surface-muted outline-none hover:text-surface-light focus-visible:ring-2"
          :class="FOCUS_RING_DEFAULT"
          aria-label="close preview"
          @click="dismissPreview"
        >
          <CloseIcon class-name="size-4" />
        </button>
      </div>
      <dl class="grid gap-1 text-xs text-surface-muted">
        <div class="flex min-w-0 flex-wrap gap-x-2">
          <dt class="shrink-0 font-medium text-surface-mid">from</dt>
          <dd class="min-w-0 break-all">{{ previewEnvelope.from_address }}</dd>
        </div>
        <div class="flex min-w-0 flex-wrap gap-x-2">
          <dt class="shrink-0 font-medium text-surface-mid">reply-to</dt>
          <dd class="min-w-0 break-all">{{ previewEnvelope.reply_to }}</dd>
        </div>
        <div class="flex min-w-0 flex-wrap gap-x-2">
          <dt class="shrink-0 font-medium text-surface-mid">to</dt>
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
  </div>
</template>
