<script setup lang="ts">
import { computed, useAttrs } from "vue";

import { pickNativeAttrs } from "@/components/ui/fieldA11y";

defineOptions({ inheritAttrs: false });

const props = withDefaults(
  defineProps<{
    variant?: "default" | "compact" | "dense" | "inset" | "ghost";
    /** Explicit background surface register; overrides variant fill when set. */
    surface?: "card" | "subtle" | "flat";
    /** Explicit padding token; overrides variant padding when set. */
    padding?: "default" | "compact" | "dense" | "none";
    /** Draw a hairline border in idle state (defaults to false for quiet separation). */
    bordered?: boolean;
    tint?: "default" | "danger";
    hoverable?: boolean;
    interactive?: boolean;
    as?: "div" | "section" | "article" | "aside" | "button" | "a" | "li" | "footer" | "header";
  }>(),
  {
    variant: "default",
    surface: undefined,
    padding: undefined,
    bordered: false,
    tint: "default",
    as: "div",
  },
);

const attrs = useAttrs();

const isNativeInteractive = computed(() => props.as === "button" || props.as === "a");

/** Non-native interactive cards need role/tabindex so focus rings activate. */
const needsKeyboardSemantics = computed(
  () => Boolean(props.interactive) && !isNativeInteractive.value,
);

const surfaceClass = computed(() => {
  if (props.tint === "danger") return "bg-status-error/10";
  if (props.surface === "card") return "bg-surface-container-low";
  if (props.surface === "subtle") return "bg-surface-container";
  if (props.surface === "flat") return "bg-transparent";
  if (props.variant === "inset") return "bg-surface-container-lowest/80";
  if (props.variant === "ghost") return "bg-transparent";
  return "bg-surface-container-low";
});

const paddingClass = computed(() => {
  if (props.padding === "default") return "p-6";
  if (props.padding === "compact") return "p-4";
  if (props.padding === "dense") return "px-3 py-2";
  if (props.padding === "none") return "p-0";
  if (props.variant === "compact") return "p-4";
  if (props.variant === "dense") return "px-3 py-2";
  if (props.variant === "inset") return "p-3";
  if (props.variant === "ghost") return "p-0";
  return "p-6";
});

const borderClass = computed(() => {
  if (props.tint === "danger") return "border-status-error/60";
  if (props.bordered) return "border-outline-variant";
  return "border-transparent";
});

const rootClass = computed(() => [
  "border rounded-xl",
  props.as === "a" && "card-as-link",
  surfaceClass.value,
  paddingClass.value,
  borderClass.value,
  props.hoverable &&
    "hover:border-accent-coral active:border-accent-coral/80 transition-colors duration-200",
  (props.interactive || props.as === "a") &&
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50 transition-colors duration-200",
  attrs.class,
]);

const rootAttrs = computed(() => {
  const rest = pickNativeAttrs(attrs);
  if (!needsKeyboardSemantics.value) {
    if (props.as === "button" && rest.type == null) {
      return { ...rest, type: "button" };
    }
    return rest;
  }
  return {
    ...rest,
    role: typeof rest.role === "string" ? rest.role : "button",
    tabindex: rest.tabindex != null ? rest.tabindex : 0,
  };
});

function onKeydown(event: KeyboardEvent): void {
  if (!needsKeyboardSemantics.value) return;
  if (event.key !== "Enter" && event.key !== " ") return;
  event.preventDefault();
  if (event.currentTarget instanceof HTMLElement) {
    event.currentTarget.click();
  }
}
</script>

<template>
  <component
    :is="as"
    v-bind="rootAttrs"
    :class="rootClass"
    :style="attrs.style"
    @keydown="onKeydown"
  >
    <slot />
  </component>
</template>
