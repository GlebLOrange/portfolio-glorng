<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import { useRoute } from "vue-router";

import CopyIcon from "@/components/icons/CopyIcon.vue";
import DownloadIcon from "@/components/icons/DownloadIcon.vue";
import ExternalLinkIcon from "@/components/icons/ExternalLinkIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useClipboard } from "@/composables/useClipboard";
import { useNotify } from "@/composables/useNotify";
import { useQrLibrary } from "@/composables/useQrLibrary";
import type { QrErrorLevel, QrGenerateResponse, QrStoredItem } from "@/types";
import { contentPreview } from "@/utils/guestQrLibrary";

const PNG_EXPORT_SIZE = 512;

const emit = defineEmits<{
  saved: [];
}>();

const route = useRoute();
const content = ref("");
const label = ref("");
const errorLevel = ref<QrErrorLevel>("M");
const generated = ref<QrGenerateResponse | null>(null);
const lastGeneratedSignature = ref<string | null>(null);
const editingId = ref<number | null>(null);
const exportingPng = ref(false);

const {
  isLocalMode,
  canReadLibrary,
  canWriteLibrary,
  loadOne,
  loadList,
  saveLocal,
  items,
  page,
  detailLoading,
} = useQrLibrary();

const { loading: creating, run: runCreate } = useApiAction();
const { loading: savingLibrary, lastError: saveLibraryError, run: runSaveLibrary } = useApiAction();
const { copy } = useClipboard();
const { toast } = useNotify();
const saveError = ref("");

const currentSignature = computed(() => `${content.value.trim()}|${errorLevel.value}`);
const isStale = computed(
  () => Boolean(generated.value) && lastGeneratedSignature.value !== currentSignature.value,
);

const canCreate = computed(() => Boolean(content.value.trim()) && !creating.value);
const canSaveLibrary = computed(
  () =>
    canWriteLibrary.value &&
    Boolean(content.value.trim()) &&
    !savingLibrary.value &&
    !creating.value,
);
const isEditing = computed(() => editingId.value != null);

const downloadStem = computed(() => {
  const raw = (generated.value?.label || label.value || "qr-code").trim() || "qr-code";
  const slug = raw
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 40);
  return slug || "qr-code";
});

function payloadBody() {
  return {
    content: content.value.trim(),
    label: label.value.trim() || null,
    error_level: errorLevel.value,
  };
}

function applyStored(item: QrStoredItem, svg?: string | null): void {
  editingId.value = item.id;
  content.value = item.content;
  label.value = item.label ?? "";
  errorLevel.value = item.error_level;
  const resolvedSvg = svg ?? item.svg ?? null;
  if (resolvedSvg) {
    generated.value = {
      content_preview: item.content_preview,
      label: item.label,
      error_level: item.error_level,
      svg: resolvedSvg,
    };
    lastGeneratedSignature.value = `${item.content.trim()}|${item.error_level}`;
  }
}

function clearEditSession(): void {
  editingId.value = null;
  content.value = "";
  label.value = "";
  errorLevel.value = "M";
  generated.value = null;
  lastGeneratedSignature.value = null;
}

function applyThisSitePreset(): void {
  content.value = `${window.location.origin}/`;
  label.value = "this site";
}

/** Prefer updating an existing row with the same payload instead of creating duplicates. */
function findDuplicateLibraryId(trimmed: string, level: QrErrorLevel): number | null {
  const preview = contentPreview(trimmed);
  const match = items.value.find(
    (item) => item.error_level === level && item.content_preview === preview,
  );
  return match?.id ?? null;
}

async function openSaved(id: number): Promise<void> {
  if (!canReadLibrary.value) return;
  const item = await loadOne(id);
  if (!item) return;
  applyStored(item);
}

async function loadSavedFromQuery(): Promise<void> {
  const raw = route.query.saved;
  const id = typeof raw === "string" ? Number.parseInt(raw, 10) : Number.NaN;
  if (!Number.isFinite(id) || id < 1) return;
  await openSaved(id);
}

async function createQr(): Promise<void> {
  if (!content.value.trim()) return;
  const sig = currentSignature.value;
  const result = await runCreate(
    () => api.post<QrGenerateResponse>("/tools/qr-generator", payloadBody()),
    { successMessage: "QR code generated", errorFallback: "Failed to generate QR code" },
  );
  if (result) {
    generated.value = result.data;
    lastGeneratedSignature.value = sig;
  }
}

async function ensureGeneratedSvg(): Promise<string | null> {
  if (generated.value?.svg && !isStale.value) {
    return generated.value.svg;
  }
  if (!content.value.trim()) return null;
  const sig = currentSignature.value;
  const result = await runCreate(
    () => api.post<QrGenerateResponse>("/tools/qr-generator", payloadBody()),
    { errorFallback: "Failed to generate QR code" },
  );
  if (!result) return null;
  generated.value = result.data;
  lastGeneratedSignature.value = sig;
  return result.data.svg;
}

async function saveToLibrary(): Promise<void> {
  if (!canWriteLibrary.value || !content.value.trim()) return;
  saveError.value = "";
  const trimmed = content.value.trim();
  const duplicateId = findDuplicateLibraryId(trimmed, errorLevel.value);
  const targetId = editingId.value ?? duplicateId;
  const isUpdate = targetId != null;

  if (isLocalMode.value) {
    const svg = await ensureGeneratedSvg();
    if (!svg) {
      saveError.value = "Generate a QR code before saving";
      return;
    }
    const result = await runSaveLibrary(
      async () => {
        const local = saveLocal({
          id: targetId,
          content: trimmed,
          label: label.value.trim() || null,
          error_level: errorLevel.value,
          svg,
        });
        if (!local.ok) {
          throw new Error(local.error);
        }
        return { data: local.item };
      },
      {
        successMessage: isUpdate ? "Saved QR updated" : "QR saved to library",
        errorFallback: "Failed to save QR code",
      },
    );
    if (result) {
      applyStored(result.data, result.data.svg);
      emit("saved");
    } else {
      saveError.value = saveLibraryError.value ?? "Failed to save QR code";
    }
    return;
  }

  const result = await runSaveLibrary(
    () =>
      isUpdate
        ? api.patch<QrStoredItem>(`/tools/qr-generator/library/${targetId}`, payloadBody())
        : api.post<QrStoredItem>("/tools/qr-generator/library", payloadBody()),
    {
      successMessage: isUpdate ? "Saved QR updated" : "QR saved to library",
      errorFallback: "Failed to save QR code",
    },
  );
  if (result) {
    applyStored(result.data, result.data.svg);
    page.value = 1;
    await loadList();
    emit("saved");
  }
}

/** data: URL — CSP img-src allows data:, not blob:. */
const previewUrl = computed(() => {
  const svg = generated.value?.svg;
  if (!svg) return "";
  return `data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}`;
});

function downloadSvg(): void {
  if (!previewUrl.value) return;
  const anchor = document.createElement("a");
  anchor.href = previewUrl.value;
  anchor.download = `${downloadStem.value}.svg`;
  anchor.click();
}

async function copySvg(): Promise<void> {
  const svg = generated.value?.svg;
  if (!svg) return;
  await copy(svg);
}

async function downloadPng(): Promise<void> {
  if (!previewUrl.value || exportingPng.value) return;
  exportingPng.value = true;
  try {
    const img = new Image();
    img.decoding = "async";
    await new Promise<void>((resolve, reject) => {
      img.onload = () => resolve();
      img.onerror = () => reject(new Error("Could not load QR SVG"));
      img.src = previewUrl.value;
    });
    const canvas = document.createElement("canvas");
    canvas.width = PNG_EXPORT_SIZE;
    canvas.height = PNG_EXPORT_SIZE;
    const ctx = canvas.getContext("2d");
    if (!ctx) {
      throw new Error("Canvas unavailable");
    }
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, PNG_EXPORT_SIZE, PNG_EXPORT_SIZE);
    ctx.drawImage(img, 0, 0, PNG_EXPORT_SIZE, PNG_EXPORT_SIZE);
    const pngUrl = canvas.toDataURL("image/png");
    const anchor = document.createElement("a");
    anchor.href = pngUrl;
    anchor.download = `${downloadStem.value}.png`;
    anchor.click();
  } catch {
    toast("Failed to export PNG", "error");
  } finally {
    exportingPng.value = false;
  }
}

const previewAlt = computed(
  () => generated.value?.label || generated.value?.content_preview || "QR code preview",
);

defineExpose({
  openSaved,
  clearEditSession,
  editingId,
});

onMounted(async () => {
  if (canReadLibrary.value) void loadList();
  await loadSavedFromQuery();
  if (editingId.value == null && !content.value.trim()) {
    applyThisSitePreset();
    void createQr();
  }
});
</script>

<template>
  <div
    class="grid h-full w-full min-w-0 grid-cols-2 gap-3 @min-[32rem]:grid-cols-[minmax(0,1fr)_16rem] @min-[32rem]:items-stretch"
  >
    <form
      id="qr-generator-form"
      class="col-span-2 flex min-h-0 min-w-0 flex-col justify-between gap-2.5 @min-[32rem]:col-span-1 @min-[32rem]:h-full"
      @submit.prevent="createQr"
    >
      <div class="flex min-w-0 flex-wrap items-end gap-2">
        <BaseInput
          v-model="content"
          label="payload"
          tip="URL, text, Wi‑Fi string, etc."
          maxlength="2000"
          compact
          class="min-w-[10rem] flex-1"
          required
        />
        <BaseSelect v-model="errorLevel" label="error correction" class="w-44 shrink-0" compact>
          <option value="L">L (~7%)</option>
          <option value="M">M (~15%)</option>
          <option value="Q">Q (~25%)</option>
          <option value="H">H (~30%)</option>
        </BaseSelect>
      </div>

      <div class="flex min-w-0 flex-wrap items-end gap-2">
        <BaseInput
          v-model="label"
          label="label"
          tip="optional"
          class="min-w-[10rem] flex-1"
          maxlength="120"
          compact
        />
        <BaseButton
          type="button"
          variant="ghost"
          size="sm"
          :icon="false"
          class="shrink-0 gap-1.5"
          @click="applyThisSitePreset"
        >
          <ExternalLinkIcon class-name="size-3.5 shrink-0" />
          use this site
        </BaseButton>
      </div>

      <p v-if="detailLoading" class="text-xs leading-4 text-surface-mid">Loading saved code…</p>
      <p v-if="saveError" class="text-xs leading-4 text-status-error" role="alert">
        {{ saveError }}
      </p>

      <div
        class="grid grid-cols-2 gap-2 @min-[32rem]:flex @min-[32rem]:flex-wrap @min-[32rem]:items-center"
      >
        <BaseButton
          v-if="isEditing"
          variant="cancel"
          type="button"
          size="sm"
          class="w-full min-w-0 @min-[32rem]:w-auto"
          @click="clearEditSession"
        >
          new / discard
        </BaseButton>
        <BaseButton
          variant="primary"
          type="submit"
          size="sm"
          :icon="false"
          class="w-full min-w-0 gap-1.5 @min-[32rem]:w-auto"
          :disabled="!canCreate"
        >
          <RefreshIcon class-name="size-4 shrink-0" />
          {{ creating ? "generating…" : "generate qr" }}
        </BaseButton>
        <BaseButton
          v-if="canWriteLibrary"
          variant="save"
          type="button"
          size="sm"
          class="w-full min-w-0 @min-[32rem]:w-auto"
          :disabled="!canSaveLibrary"
          @click="saveToLibrary"
        >
          {{ savingLibrary ? "saving…" : isEditing ? "update saved qr" : "save to library" }}
        </BaseButton>
        <BaseButton
          v-if="previewUrl"
          variant="secondary"
          type="button"
          size="sm"
          class="w-full min-w-0 gap-1.5 @min-[32rem]:w-auto"
          :icon="false"
          @click="downloadSvg"
        >
          <DownloadIcon class-name="size-4 shrink-0" />
          SVG
        </BaseButton>
        <BaseButton
          v-if="previewUrl"
          variant="secondary"
          type="button"
          size="sm"
          class="w-full min-w-0 gap-1.5 @min-[32rem]:w-auto"
          :icon="false"
          :disabled="exportingPng"
          @click="downloadPng"
        >
          <DownloadIcon class-name="size-4 shrink-0" />
          {{ exportingPng ? "exporting…" : "PNG" }}
        </BaseButton>
        <BaseButton
          v-if="previewUrl"
          variant="ghost"
          type="button"
          size="sm"
          class="w-full min-w-0 gap-1.5 @min-[32rem]:w-auto"
          :icon="false"
          @click="copySvg"
        >
          <CopyIcon class-name="size-4 shrink-0" />
          copy SVG
        </BaseButton>
      </div>
    </form>

    <div
      class="col-span-2 mx-auto flex w-full max-w-[min(100%,16rem)] shrink-0 flex-col gap-1.5 @min-[32rem]:col-span-1 @min-[32rem]:col-start-2 @min-[32rem]:mx-0 @min-[32rem]:h-full @min-[32rem]:max-w-none @min-[32rem]:pt-3"
    >
      <div
        class="flex aspect-square w-full items-center justify-center rounded-lg border border-surface-border bg-white p-2 transition-opacity"
        :class="isStale ? 'opacity-75' : 'opacity-100'"
      >
        <p v-if="!previewUrl" class="px-3 text-center text-sm text-surface-mid">
          Generate a code to preview it here.
        </p>
        <img
          v-else
          :src="previewUrl"
          :alt="previewAlt"
          width="256"
          height="256"
          class="h-full w-full object-contain"
        />
      </div>
      <p v-if="isStale" class="text-center text-xs text-surface-muted" role="status">
        payload changed — regenerate to update
      </p>
    </div>
  </div>
</template>
