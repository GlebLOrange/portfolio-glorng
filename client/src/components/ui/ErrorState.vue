<script setup lang="ts">
import BaseButton from "@/components/ui/BaseButton.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import SyncIcon from "@/components/icons/SyncIcon.vue";
import { Card } from "@/components/ui/card";

withDefaults(
  defineProps<{
    message: string;
    retryLabel?: string;
    showRetry?: boolean;
    /** Icon for the retry control — sync for calendar/live sync, refresh otherwise. */
    retryIcon?: "refresh" | "sync";
    /** Strip above still-visible content (profile/portfolio soft failures). */
    compact?: boolean;
  }>(),
  {
    retryLabel: "retry",
    showRetry: false,
    retryIcon: "refresh",
    compact: false,
  },
);

const emit = defineEmits<{ retry: [] }>();
</script>

<template>
  <Card
    as="section"
    role="alert"
    :class="
      compact
        ? 'border border-surface-border !p-0'
        : '!p-8 text-center border-transparent'
    "
  >
    <div
      :class="
        compact
          ? 'flex flex-wrap items-center justify-between gap-3 px-3 py-2'
          : undefined
      "
    >
      <p
        :class="
          compact
            ? 'mb-0 min-w-0 flex-1 text-left text-meta text-status-error'
            : 'mb-4 text-sm text-status-error'
        "
      >
        {{ message }}
      </p>
      <BaseButton
        v-if="showRetry"
        variant="ghost"
        size="sm"
        :icon="false"
        class="gap-1.5 shrink-0"
        @click="emit('retry')"
      >
        <SyncIcon v-if="retryIcon === 'sync'" class-name="size-4" />
        <RefreshIcon v-else class-name="size-4" />
        {{ retryLabel }}
      </BaseButton>
    </div>
  </Card>
</template>
