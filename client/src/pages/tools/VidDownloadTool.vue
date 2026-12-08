<script setup lang="ts">
import { computed, ref } from "vue";

import AdminFilterChip from "@/components/admin/AdminFilterChip.vue";
import AdminFilterDropdown from "@/components/admin/AdminFilterDropdown.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import PageShell from "@/components/layout/PageShell.vue";
import ToolLayout from "@/components/layout/ToolLayout.vue";
import CollapsibleUsageGuide from "@/components/ui/CollapsibleUsageGuide.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import IconActionButton from "@/components/ui/IconActionButton.vue";
import { Card } from "@/components/ui/card";
import { familyBadgeClass } from "@/constants/httpStatusColors";
import { api } from "@/composables/useApi";
import { useNotify } from "@/composables/useNotify";
import { getApiErrorMessageFromBlob } from "@/types/api";
import axios from "axios";

const ALLOWED_HOST_ROOTS = ["youtube.com", "youtu.be", "vimeo.com"] as const;

const url = ref("");
const format = ref("best");
const audioOnly = ref(false);
const loading = ref(false);
const toolDisabled = ref(false);
const { toast } = useNotify();

const formats = [
  { value: "best", label: "best (auto)", badge: "MP4 · Best" },
  { value: "bestvideo+bestaudio/best", label: "best video + audio", badge: "MP4 · Best A/V" },
  { value: "bestvideo[height<=1080]+bestaudio/best", label: "1080p max", badge: "MP4 · 1080p" },
  { value: "bestvideo[height<=720]+bestaudio/best", label: "720p max", badge: "MP4 · 720p" },
  { value: "bestaudio/best", label: "best audio", badge: "Audio · Best" },
];

const optionLabels = computed(() => [...formats.map((item) => item.label), "audio"]);

const hasCustomOptions = computed(() => audioOnly.value || format.value !== "best");

/** Always visible on the options trigger so defaults are not hidden. */
const optionsActiveLabel = computed(() => {
  if (audioOnly.value) return "MP3 · Audio only";
  const selected = formats.find((item) => item.value === format.value);
  return selected?.badge ?? "MP4 · Best";
});

function normalizeUrlCandidate(raw: string): string {
  const trimmed = raw.trim();
  if (!trimmed) return "";
  if (/^https?:\/\//i.test(trimmed)) return trimmed;
  return `https://${trimmed}`;
}

function isAllowedHost(hostname: string): boolean {
  const host = hostname.toLowerCase().replace(/\.+$/, "");
  return ALLOWED_HOST_ROOTS.some((root) => host === root || host.endsWith(`.${root}`));
}

const urlError = computed(() => {
  const raw = url.value.trim();
  if (!raw) return "";
  let parsed: URL;
  try {
    parsed = new URL(normalizeUrlCandidate(raw));
  } catch {
    return "Enter a valid http(s) URL";
  }
  if (parsed.protocol !== "http:" && parsed.protocol !== "https:") {
    return "URL must use http or https";
  }
  if (!parsed.hostname || !isAllowedHost(parsed.hostname)) {
    return "Only YouTube and Vimeo URLs are allowed";
  }
  return "";
});

const canDownload = computed(
  () => Boolean(url.value.trim()) && !urlError.value && !loading.value && !toolDisabled.value,
);

async function pasteUrl(): Promise<void> {
  try {
    const text = await navigator.clipboard.readText();
    if (!text.trim()) {
      toast("Clipboard is empty", "error");
      return;
    }
    url.value = text.trim();
  } catch {
    toast("Could not read clipboard", "error");
  }
}

async function download(): Promise<void> {
  if (!canDownload.value) return;
  const normalized = normalizeUrlCandidate(url.value);
  url.value = normalized;
  if (urlError.value) return;

  loading.value = true;

  try {
    const resp = await api.post(
      "/tools/vid-download",
      {
        url: normalized,
        format: format.value,
        audio_only: audioOnly.value,
      },
      { responseType: "blob" },
    );

    const disposition = resp.headers["content-disposition"] ?? "";
    const match = disposition.match(/filename="?(.+?)"?$/);
    const filename = match?.[1] ?? "download";

    const blob = new Blob([resp.data]);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
    URL.revokeObjectURL(link.href);

    toast("Download complete", "success");
  } catch (err) {
    if (axios.isAxiosError(err) && err.response?.status === 404) {
      toolDisabled.value = true;
      toast("This tool is turned off on this server.", "error");
      return;
    }
    const msg = await getApiErrorMessageFromBlob(err, "Download failed");
    toast(msg, "error");
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <PageShell
    title="video downloader"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'video downloader' }]"
    back-to="/tools"
    body-width="column"
  >
    <p
      v-if="toolDisabled"
      class="mb-4 w-full self-stretch rounded-lg border border-surface-border bg-surface-card px-3 py-2 text-sm text-surface-sage"
      role="status"
    >
      This tool is turned off on this server.
    </p>
    <ToolLayout v-else>
      <Card class="w-full">
        <form class="flex w-full min-w-0 flex-col gap-3" @submit.prevent="download">
          <div class="flex w-full min-w-0 flex-wrap items-center gap-2">
            <AdminFilterDropdown
              label="options"
              :show-clear="false"
              :match-trigger-width="false"
              :has-active-filters="hasCustomOptions"
              :active-label="optionsActiveLabel"
              :option-labels="optionLabels"
            >
              <BaseSelect id="vid-download-quality" v-model="format" compact label="quality">
                <option v-for="f in formats" :key="f.value" :value="f.value">
                  {{ f.label }}
                </option>
              </BaseSelect>

              <AdminFilterChip
                label="audio only"
                :active="audioOnly"
                :color-class="familyBadgeClass('1xx')"
                @click="audioOnly = !audioOnly"
              />
            </AdminFilterDropdown>

            <BaseButton
              variant="primary"
              type="submit"
              :icon="false"
              class="ml-auto shrink-0 gap-1.5"
              :disabled="!canDownload"
            >
              <DownloadIcon class-name="size-4 shrink-0" />
              {{ loading ? "downloading…" : "download" }}
            </BaseButton>
          </div>

          <div class="flex w-full min-w-0 items-end gap-2">
            <BaseInput
              v-model="url"
              label="url"
              label-align="start"
              tip="https://youtube.com/… or vimeo.com/…"
              :error="url.trim() ? urlError : undefined"
              class="min-w-0 flex-1"
              spellcheck="false"
              autocomplete="url"
            >
              <template #suffix>
                <IconActionButton
                  action="create"
                  size="field"
                  transparent-idle
                  aria-label="paste URL from clipboard"
                  title="paste"
                  @click="pasteUrl"
                >
                  <span class="px-0.5 text-xs font-medium">paste</span>
                </IconActionButton>
              </template>
            </BaseInput>

            <CollapsibleUsageGuide compact title="Supported sites & formats">
              <div
                class="min-w-0 max-w-full space-y-4 break-words text-sm text-surface-light [overflow-wrap:anywhere]"
              >
                <div>
                  <h3 class="mb-2 font-bold text-accent-coral">Supported sites</h3>
                  <p class="text-surface-mid">
                    YouTube and Vimeo public http(s) URLs only. Private or local addresses are
                    rejected.
                  </p>
                </div>
                <div>
                  <h3 class="mb-2 font-bold text-accent-coral">Format selection</h3>
                  <p class="mb-1 text-surface-mid">
                    Quality options map to yt-dlp
                    <code class="text-accent-coral">-f</code> strings. Audio only extracts MP3.
                  </p>
                </div>
                <div>
                  <h3 class="mb-2 font-bold text-accent-coral">Limits</h3>
                  <p class="text-surface-mid">
                    Max 500 MB and 2 minutes per request. One download per IP at a time; five per
                    hour.
                  </p>
                </div>
                <a
                  href="https://github.com/yt-dlp/yt-dlp#readme"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="inline-block text-accent-coral transition-colors hover:text-accent-coral/80"
                >
                  Full yt-dlp documentation &rarr;
                </a>
              </div>
            </CollapsibleUsageGuide>
          </div>
        </form>
      </Card>
    </ToolLayout>
  </PageShell>
</template>
