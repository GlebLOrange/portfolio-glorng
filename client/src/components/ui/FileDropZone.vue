<script setup lang="ts">
import { computed, ref, useId, useTemplateRef } from "vue";

const props = withDefaults(
  defineProps<{
    /** Accessible name for the drop zone control. */
    ariaLabel?: string;
    /** Optional accept attribute for the hidden file input (e.g. ".csv,.json"). */
    accept?: string;
    /** Optional hint shown under the browse copy; wired via aria-describedby. */
    hint?: string;
    /** Selected file display name (empty when none). */
    selectedName?: string;
    /** Extra class on the outer drop zone. */
    class?: string;
  }>(),
  {
    ariaLabel: "choose a file",
  },
);

const emit = defineEmits<{
  select: [file: File];
}>();

const dragDepth = ref(0);
const dragOver = computed(() => dragDepth.value > 0);
const fileInputRef = useTemplateRef<HTMLInputElement>("fileInput");
const hintId = useId();
const describedBy = computed(() => (props.selectedName || !props.hint ? undefined : hintId));

function matchesAccept(file: File, accept?: string): boolean {
  if (!accept || !accept.trim()) return true;
  const rules = accept
    .split(",")
    .map((rule) => rule.trim().toLowerCase())
    .filter(Boolean);
  if (rules.length === 0) return true;
  const name = file.name.toLowerCase();
  const mime = file.type.toLowerCase();
  return rules.some((rule) => {
    if (rule.startsWith(".")) return name.endsWith(rule);
    if (rule.endsWith("/*")) return mime.startsWith(rule.slice(0, -1));
    return mime === rule;
  });
}

function openPicker(): void {
  fileInputRef.value?.click();
}

function onFileSelect(event: Event): void {
  if (!(event.target instanceof HTMLInputElement)) return;
  const file = event.target.files?.[0];
  if (file) emit("select", file);
  // Allow re-selecting the same file without requiring parent clear().
  event.target.value = "";
}

function onDragEnter(): void {
  dragDepth.value += 1;
}

function onDragLeave(): void {
  dragDepth.value = Math.max(0, dragDepth.value - 1);
}

function onDrop(event: DragEvent): void {
  dragDepth.value = 0;
  const file = event.dataTransfer?.files?.[0];
  if (file && matchesAccept(file, props.accept)) emit("select", file);
}

function clear(): void {
  if (fileInputRef.value) fileInputRef.value.value = "";
}

defineExpose({ clear });
</script>

<template>
  <div
    :class="[
      'rounded-lg border-2 border-dashed text-center transition-colors',
      dragOver
        ? 'border-accent-coral bg-accent-coral/10'
        : 'border-surface-border hover:border-accent-coral',
      props.class,
    ]"
  >
    <input
      ref="fileInput"
      type="file"
      class="hidden"
      :accept="accept"
      :aria-label="ariaLabel"
      @change="onFileSelect"
    />

    <div
      role="button"
      tabindex="0"
      :aria-label="ariaLabel"
      :aria-describedby="describedBy"
      class="cursor-pointer rounded-lg p-8 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
      @click="openPicker"
      @keydown.enter.prevent="openPicker"
      @keydown.space.prevent="openPicker"
      @dragenter.prevent="onDragEnter"
      @dragover.prevent
      @dragleave="onDragLeave"
      @drop.prevent="onDrop"
    >
      <p v-if="selectedName" class="text-sm text-surface-light">{{ selectedName }}</p>
      <template v-else>
        <p class="text-sm text-surface-mid">drop a file here or click to browse</p>
        <p v-if="hint" :id="hintId" class="mt-1 text-xs text-surface-mid">{{ hint }}</p>
      </template>
    </div>

    <!-- Nested actions (e.g. load sample) live inside the dashed box, outside the browse control. -->
    <div v-if="$slots.default" class="flex flex-wrap items-center justify-center gap-2 px-8 pb-8">
      <slot />
    </div>
  </div>
</template>
