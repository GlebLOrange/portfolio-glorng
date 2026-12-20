<script setup lang="ts">
import ContactIcon from "@/components/contact/ContactIcon.vue";
import type { ContactLink } from "@/constants/contactMeta";
import { computed } from "vue";

const props = defineProps<{
  link: ContactLink;
}>();

const isExternal = computed(() => /^https?:/i.test(props.link.href));
</script>

<template>
  <a
    :href="link.href"
    :target="isExternal ? '_blank' : undefined"
    :rel="isExternal ? 'noopener noreferrer' : undefined"
    class="contact-link-chip inline-flex h-11 items-center gap-1.5 rounded-full border border-transparent bg-surface-grid px-4 text-sm text-surface-sage transition-colors hover:border-accent-coral hover:text-surface-light focus-visible:border-accent-coral focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral"
  >
    <ContactIcon :id="link.id" class="size-4 shrink-0" />
    {{ link.label }}
    <span v-if="isExternal" class="sr-only">(opens in new tab)</span>
  </a>
</template>
