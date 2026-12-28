<script setup lang="ts">
import { computed, ref } from "vue";

import AdminTabBar from "@/components/admin/AdminTabBar.vue";
import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import CloseIcon from "@/components/icons/CloseIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import SearchChatMessages from "@/components/search/SearchChatMessages.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseTextarea from "@/components/ui/BaseTextarea.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { Card } from "@/components/ui/card";
import { useAiChat } from "@/composables/useAiChat";

const AI_CHAT_TABS = [
  { id: "chat", label: "chat", icon: "queue" as const },
  { id: "settings", label: "settings", icon: "settings" as const },
] as const;

const STARTER_PROMPTS = [
  "Summarize what this portfolio stack is good for",
  "Explain how Groq rate limits show up in this chat",
  "Draft a short note on streaming SSE chat APIs",
] as const;

const PROVIDER_EXAMPLES = [
  {
    name: "Groq",
    env: `GROQ_API_KEY=gsk_...
GROQ_CHAT_MODEL=openai/gpt-oss-120b`,
  },
] as const;

const activeTab = ref("chat");
const chatEnd = ref<HTMLElement | null>(null);

const {
  chatConfig,
  configLoading,
  configFailed,
  loadConfig,
  isReady,
  canSend,
  providerLabel,
  modelLabel,
  messages,
  input,
  loading,
  clear,
  handleSend,
  handleStop,
  applyStarter,
} = useAiChat(chatEnd);

const canSubmit = computed(
  () => Boolean(input.value.trim()) && isReady.value && canSend.value && !loading.value,
);

const unavailableNotice = computed((): string | null => {
  if (configLoading.value) return null;
  if (configFailed.value) {
    return "AI chat backend is unreachable right now. Retry or check server status.";
  }
  if (!canSend.value) {
    return "Superuser permission is required to send messages.";
  }
  if (!chatConfig.value?.configured) {
    return "GROQ_API_KEY is not configured on this server. Open settings to review setup.";
  }
  if (!chatConfig.value?.enabled) {
    return "AI chat is turned off on this server (AI_CHAT_ENABLED=false).";
  }
  return null;
});

function openSettings(): void {
  activeTab.value = "settings";
}
</script>

<template>
  <div class="flex w-full min-w-0 flex-col gap-6">
    <div class="flex flex-wrap items-center justify-between gap-2">
      <AdminTabBar
        v-model="activeTab"
        panel-id-prefix="ai-chat"
        segmented
        :tabs="[...AI_CHAT_TABS]"
        aria-label="ai chat sections"
      />
      <span class="font-data text-xs text-surface-mid">5 messages / 5 min limit</span>
    </div>

    <div
      v-if="unavailableNotice && activeTab === 'chat'"
      class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-status-warning/35 bg-status-warning/10 px-3 py-2 text-sm text-status-warning"
      role="status"
    >
      <p class="min-w-0 flex-1">{{ unavailableNotice }}</p>
      <BaseButton
        v-if="configFailed"
        variant="ghost"
        type="button"
        :icon="false"
        class="w-auto gap-1.5"
        @click="loadConfig"
      >
        <RefreshIcon class-name="size-3.5 shrink-0" />
        retry
      </BaseButton>
      <BaseButton
        v-else-if="canSend"
        variant="ghost"
        type="button"
        :icon="false"
        class="w-auto"
        @click="openSettings"
      >
        settings
      </BaseButton>
    </div>

    <Card
      v-if="activeTab === 'chat'"
      id="ai-chat-panel-chat"
      role="tabpanel"
      aria-labelledby="ai-chat-tab-chat"
      variant="compact"
      class="flex h-[65vh] w-full flex-col"
    >
      <div class="mb-4 flex flex-wrap items-center gap-3 border-b border-surface-border pb-3">
        <span class="font-data text-xs text-surface-mid">
          {{ providerLabel }}
        </span>
        <span class="text-xs text-surface-mid/60" aria-hidden="true">·</span>
        <span class="font-data text-xs text-surface-mid">{{ modelLabel }}</span>
        <div class="ml-auto flex items-center gap-2">
          <span
            v-if="configLoading"
            class="text-xs text-surface-mid"
            role="status"
            aria-live="polite"
          >
            loading…
          </span>
          <span v-else-if="configFailed" class="text-xs text-status-warning">offline</span>
          <span v-else-if="!isReady" class="text-xs text-status-warning">not configured</span>
          <span v-else-if="!canSend" class="text-xs text-status-warning">superuser only</span>
          <span
            v-else-if="loading"
            class="inline-flex items-center gap-2 text-xs text-accent-coral"
            role="status"
            aria-live="polite"
          >
            <span class="size-1.5 animate-pulse rounded-full bg-accent-coral" aria-hidden="true" />
            streaming
          </span>
          <BaseButton
            v-if="messages.length > 0 && !loading"
            variant="ghost"
            type="button"
            :icon="false"
            class="w-auto gap-1.5"
            @click="clear"
          >
            <CloseIcon class-name="size-3.5 shrink-0" />
            clear
          </BaseButton>
        </div>
      </div>

      <div class="mb-4 flex-1 overflow-y-auto pr-1">
        <SearchChatMessages
          :messages="messages"
          :loading="loading"
          show-role-labels
          empty-message="ask anything — responses stream from the configured Groq model"
          user-class="bg-accent-coral/10 border border-accent-coral/20 text-surface-light ml-8"
          assistant-class="bg-surface-dark border border-surface-border text-surface-sage mr-8"
        >
          <template #empty>
            <div class="mx-auto flex max-w-lg flex-col items-center gap-3">
              <div class="flex flex-wrap justify-center gap-2">
                <ToolbarPillButton
                  v-for="prompt in STARTER_PROMPTS"
                  :key="prompt"
                  type="button"
                  class="w-auto max-w-full"
                  :disabled="loading || !isReady || !canSend"
                  :title="prompt"
                  @click="applyStarter(prompt)"
                >
                  <span class="max-w-[14rem] truncate sm:max-w-[18rem]">{{ prompt }}</span>
                </ToolbarPillButton>
              </div>
              <ToolbarPillButton type="button" class="w-auto" @click="openSettings">
                model / setup
              </ToolbarPillButton>
            </div>
          </template>
          <template #end>
            <div ref="chatEnd" />
          </template>
        </SearchChatMessages>
      </div>

      <div class="border-t border-surface-border pt-4">
        <form class="flex w-full flex-col gap-2" @submit.prevent="handleSend">
          <div class="flex w-full min-w-0 items-center gap-2">
            <BaseTextarea
              v-model="input"
              class="min-w-0 flex-1 [&_textarea]:resize-none"
              :rows="1"
              compact
              label="message"
              tip="message the assistant…"
              :disabled="loading || !isReady || !canSend"
              @keydown.enter.exact.prevent="handleSend"
            />
            <div class="flex shrink-0 flex-row flex-wrap items-center justify-end gap-2">
              <ToolbarPillButton
                v-if="loading"
                action="cancel"
                type="button"
                class="w-auto"
                @click="handleStop"
              >
                stop
              </ToolbarPillButton>
              <ToolbarPillButton
                v-else
                action="save"
                type="submit"
                class="w-auto"
                :disabled="!canSubmit"
                :selected="canSubmit"
              >
                send
              </ToolbarPillButton>
            </div>
          </div>
          <p
            v-if="loading"
            class="inline-flex items-center gap-1.5 text-xs text-accent-coral"
            role="status"
          >
            <span class="size-1.5 animate-pulse rounded-full bg-accent-coral" aria-hidden="true" />
            streaming — press stop to cancel
          </p>
        </form>
      </div>
    </Card>

    <Card
      v-else-if="activeTab === 'settings'"
      id="ai-chat-panel-settings"
      role="tabpanel"
      aria-labelledby="ai-chat-tab-settings"
      variant="compact"
      class="w-full min-w-0 space-y-4"
    >
      <section class="min-w-0 space-y-2">
        <div class="flex min-w-0 items-center justify-between gap-3">
          <h2 class="text-sm font-semibold lowercase text-surface-light">current setup</h2>
          <BaseButton
            variant="ghost"
            type="button"
            :icon="false"
            class="w-auto shrink-0 gap-1.5"
            :disabled="configLoading"
            @click="loadConfig"
          >
            <RefreshIcon class-name="size-3.5 shrink-0" />
            refresh
          </BaseButton>
        </div>
        <p v-if="configLoading" class="text-sm lowercase text-surface-mid">loading…</p>
        <dl v-else-if="chatConfig" class="grid min-w-0 gap-1.5 text-sm">
          <div class="flex min-w-0 gap-2">
            <dt class="w-28 shrink-0 lowercase text-surface-mid">provider</dt>
            <dd class="min-w-0 break-words text-surface-light">{{ providerLabel }}</dd>
          </div>
          <div class="flex min-w-0 gap-2">
            <dt class="w-28 shrink-0 lowercase text-surface-mid">model</dt>
            <dd class="min-w-0 break-all font-data text-xs text-surface-light">
              {{ modelLabel }}
            </dd>
          </div>
          <div class="flex min-w-0 gap-2">
            <dt class="w-28 shrink-0 lowercase text-surface-mid">base url</dt>
            <dd class="min-w-0 break-all font-data text-xs text-surface-light">
              {{ chatConfig.base_url ?? "Groq API" }}
            </dd>
          </div>
          <div class="flex min-w-0 gap-2">
            <dt class="w-28 shrink-0 lowercase text-surface-mid">api key</dt>
            <dd
              class="min-w-0 lowercase"
              :class="chatConfig.configured ? 'text-status-success' : 'text-status-warning'"
            >
              {{ chatConfig.configured ? "configured" : "missing" }}
            </dd>
          </div>
          <div class="flex min-w-0 gap-2">
            <dt class="w-28 shrink-0 lowercase text-surface-mid">enabled</dt>
            <dd class="min-w-0 lowercase text-surface-light">
              {{ chatConfig.enabled ? "yes" : "no" }}
            </dd>
          </div>
        </dl>
      </section>

      <details
        v-if="chatConfig?.configured"
        class="group min-w-0 w-full overflow-hidden rounded-md border border-surface-border/60 open:border-surface-border"
      >
        <summary
          class="flex min-h-11 cursor-pointer list-none items-center gap-1.5 rounded-lg px-2 py-1.5 text-sm font-semibold lowercase text-surface-light outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50 [&::-webkit-details-marker]:hidden"
        >
          <ChevronIcon class-name="size-3.5 group-open:rotate-180" />
          troubleshooting
        </summary>
        <ul
          class="list-disc space-y-2 break-words border-t border-surface-border/60 px-2 py-2 pl-7 text-xs leading-relaxed text-surface-mid"
        >
          <li>
            <strong class="font-medium text-surface-light">Quota or rate limit</strong> — wait for
            the retry window, then try again. Check RPM limits in
            <a
              class="text-accent-coral transition-colors hover:text-accent-coral/80"
              href="https://console.groq.com/"
              rel="noopener noreferrer"
              target="_blank"
            >
              Groq Console
            </a>
            . Disable competing features in
            <code class="break-all text-surface-sage">.env</code> while testing chat:
            <code class="break-all text-surface-sage">TASK_INTAKE_AI_ENABLED=false</code>,
            <code class="break-all text-surface-sage">NEWS_INGEST_ENABLED=false</code>
          </li>
          <li>
            <strong class="font-medium text-surface-light">App rate limit</strong> — this tool caps
            chat to 5 messages per 5 minutes per signed-in superuser
          </li>
          <li>
            <strong class="font-medium text-surface-light">After .env changes</strong> — set
            <code class="break-all text-surface-sage">GROQ_API_KEY</code>,
            <code class="break-all text-surface-sage">GROQ_CHAT_MODEL</code>, and
            <code class="break-all text-surface-sage">AI_CHAT_ENABLED=true</code>, then restart the
            backend
          </li>
        </ul>
      </details>

      <details
        class="group min-w-0 w-full overflow-hidden rounded-md border border-surface-border/60 open:border-surface-border"
      >
        <summary
          class="flex min-h-11 cursor-pointer list-none items-center gap-1.5 rounded-lg px-2 py-1.5 text-sm font-semibold lowercase text-surface-light outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50 [&::-webkit-details-marker]:hidden"
        >
          <ChevronIcon class-name="size-3.5 group-open:rotate-180" />
          how it works
        </summary>
        <div
          class="space-y-2 break-words border-t border-surface-border/60 px-2 py-2 text-xs leading-relaxed text-surface-mid"
        >
          <p>
            Superuser-only plain LLM chat. Set
            <code class="break-all text-surface-sage">GROQ_API_KEY</code> and
            <code class="break-all text-surface-sage">GROQ_CHAT_MODEL</code> in your server
            <code class="break-all text-surface-sage">.env</code>, then restart the backend. Set
            <code class="break-all text-surface-sage">AI_CHAT_ENABLED=false</code> to hide this tool
            entirely
          </p>
          <p>
            The same Groq key is shared by AI chat, news ingest, and task intake. Groq enforces
            per-model RPM limits. This app also caps chat to 5 messages per 5 minutes per superuser
          </p>
        </div>
      </details>

      <details
        class="group min-w-0 w-full overflow-hidden rounded-md border border-surface-border/60 open:border-surface-border"
      >
        <summary
          class="flex min-h-11 cursor-pointer list-none items-center gap-1.5 rounded-lg px-2 py-1.5 text-sm font-semibold lowercase text-surface-light outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50 [&::-webkit-details-marker]:hidden"
        >
          <ChevronIcon class-name="size-3.5 group-open:rotate-180" />
          example .env snippets
        </summary>
        <div class="min-w-0 space-y-3 border-t border-surface-border/60 px-2 py-2">
          <div
            v-for="example in PROVIDER_EXAMPLES"
            :key="example.name"
            class="min-w-0 space-y-2 overflow-hidden rounded-lg border border-surface-border bg-surface-dark p-2.5"
          >
            <p class="text-xs font-medium text-surface-light">{{ example.name }}</p>
            <pre
              class="max-w-full whitespace-pre-wrap break-all font-data text-xs text-surface-sage"
              >{{ example.env }}</pre>
          </div>
          <p class="break-words text-xs text-surface-mid">
            Get a key from
            <a
              class="text-accent-coral transition-colors hover:text-accent-coral/80"
              href="https://console.groq.com/keys"
              rel="noopener noreferrer"
              target="_blank"
            >
              Groq Console
            </a>
            and restart the backend after changing server env
          </p>
        </div>
      </details>
    </Card>
  </div>
</template>
