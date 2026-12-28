<script setup lang="ts">
import EyeIcon from "@/components/icons/EyeIcon.vue";
import StarIcon from "@/components/icons/StarIcon.vue";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseDrawer from "@/components/ui/BaseDrawer.vue";
import DrawerFooterActions from "@/components/ui/DrawerFooterActions.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { feedbackStatusClass } from "@/constants/filterColors";
import { formatDate } from "@/utils/format";

interface FeedbackItem {
  id: number;
  email: string;
  theme: string;
  message: string;
  author_name?: string;
  rating?: number | null;
  is_public?: boolean;
  status: string;
  created_at: string;
}

defineProps<{
  open: boolean;
  item: FeedbackItem | null;
}>();

const emit = defineEmits<{
  close: [];
  reply: [];
  "toggle-visibility": [];
}>();

function displayMessage(message: string): string {
  return message.replace(/\.+\s*$/, "").trimEnd();
}
</script>

<template>
  <BaseDrawer
    :open="open && item !== null"
    :title="item?.theme ?? 'feedback'"
    :header-class="item ? feedbackStatusClass(item.status) : undefined"
    max-width="md"
    @close="emit('close')"
  >
    <template v-if="item">
      <div class="mb-4 flex flex-wrap items-center gap-x-2.5 gap-y-1 text-xs text-surface-muted">
        <span v-if="item.author_name" class="font-medium text-surface-light">
          {{ item.author_name }}
        </span>
        <span>{{ item.email }}</span>
        <span aria-hidden="true">·</span>
        <span>{{ formatDate(item.created_at) }}</span>
      </div>

      <div class="mb-4 flex flex-wrap items-center gap-2">
        <span
          v-if="item.rating != null"
          class="inline-flex items-center gap-1 rounded-md bg-surface-grid px-2 py-0.5 font-data text-xs text-surface-light"
          :aria-label="`${item.rating} out of 5 stars`"
        >
          <StarIcon class-name="size-3.5 text-accent-coral" filled />
          {{ item.rating }}/5
        </span>
        <span
          class="inline-flex items-center rounded-md px-2 py-0.5 font-data text-xs"
          :class="
            item.is_public
              ? 'bg-status-success/15 text-status-success'
              : 'bg-surface-grid text-surface-muted'
          "
        >
          {{ item.is_public ? "published on /reviews" : "private" }}
        </span>
      </div>

      <p class="whitespace-pre-wrap break-words text-sm leading-relaxed text-surface-sage">
        {{ displayMessage(item.message) }}
      </p>
    </template>

    <template #footer>
      <DrawerFooterActions>
        <template #dismiss>
          <BaseButton variant="cancel" danger size="sm" @click="emit('close')"> close </BaseButton>
        </template>
        <template #primary>
          <div class="flex flex-wrap items-center gap-2">
            <BaseButton
              v-if="item"
              variant="secondary"
              size="sm"
              :icon="false"
              @click="emit('toggle-visibility')"
            >
              <EyeIcon class-name="size-4 shrink-0" />
              {{ item.is_public ? "hide review" : "publish review" }}
            </BaseButton>
            <ToolbarPillButton action="save" @click="emit('reply')">reply</ToolbarPillButton>
          </div>
        </template>
      </DrawerFooterActions>
    </template>
  </BaseDrawer>
</template>
