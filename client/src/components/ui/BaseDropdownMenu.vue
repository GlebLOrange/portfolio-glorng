<script setup lang="ts">
import { computed, nextTick, ref, useId, useSlots, useTemplateRef, watch } from "vue";

import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import { useOpenElementListeners } from "@/composables/useOpenElementListeners";
import {
  classesForActionButton,
  SEMANTIC_ACTION_HTTP_FAMILY,
  type SemanticButtonAction,
} from "@/constants/actionButtonVariants";
import {
  ACTION_PILL_SHAPE,
  actionFamilyClass,
  iconActionClass,
  type HttpStatusFamily,
} from "@/constants/httpStatusColors";

const props = withDefaults(
  defineProps<{
    /** Accessible name for the icon trigger (required for icon-only defaults). */
    ariaLabel?: string;
    /** Menu opens below (default) or above the trigger. */
    placement?: "bottom" | "top";
    /** Custom `#trigger` is an icon (no chevron / labeled width). */
    iconOnly?: boolean;
    /** Prefer over raw `family` — edit menus use `action="edit"`. */
    action?: SemanticButtonAction;
    family?: HttpStatusFamily;
  }>(),
  {
    ariaLabel: "actions",
    placement: "bottom",
    iconOnly: false,
    family: "1xx",
  },
);

const slots = useSlots();
const open = ref(false);
const rootRef = useTemplateRef<HTMLElement>("root");
const triggerRef = useTemplateRef<HTMLButtonElement>("trigger");
const menuRef = useTemplateRef<HTMLElement>("menu");
/** Shared min width so trigger and menu stay aligned (no jump). */
const sharedMinWidthPx = ref<number | null>(null);
let previouslyFocused: HTMLElement | null = null;
let shouldRestoreFocus = true;

const hasCustomTrigger = computed(() => Boolean(slots.trigger));
const isLabeledTrigger = computed(() => hasCustomTrigger.value && !props.iconOnly);

const menuPositionClass = computed(() =>
  props.placement === "top" ? "bottom-full mb-1" : "top-full mt-1",
);

const resolvedFamily = computed((): HttpStatusFamily =>
  props.action ? SEMANTIC_ACTION_HTTP_FAMILY[props.action] : props.family,
);

const pillShape = ACTION_PILL_SHAPE;

const triggerClass = computed(() => {
  if (isLabeledTrigger.value) {
    // Labeled triggers match ToolbarPillButton — semantic actions use role paint.
    if (props.action) {
      return [
        pillShape,
        classesForActionButton({ variant: props.action, selected: open.value }),
        "w-full",
      ];
    }
    return [actionFamilyClass(resolvedFamily.value, open.value), "w-full"];
  }
  // Icon-only — h-11 square chrome.
  return iconActionClass(resolvedFamily.value, open.value);
});

const rootStyle = computed(() =>
  sharedMinWidthPx.value != null ? { minWidth: `${sharedMinWidthPx.value}px` } : undefined,
);

function getMenuItems(): HTMLElement[] {
  const menu = menuRef.value;
  if (!menu) return [];
  return Array.from(menu.querySelectorAll<HTMLElement>('[role="menuitem"]')).filter(
    (item) =>
      item.tabIndex >= 0 &&
      !item.hasAttribute("disabled") &&
      item.getAttribute("aria-disabled") !== "true",
  );
}

function longestMenuItemWidth(menu: HTMLElement): number {
  let longest = 0;
  for (const item of menu.querySelectorAll<HTMLElement>('[role="menuitem"]')) {
    const previousWidth = item.style.width;
    const previousMinWidth = item.style.minWidth;
    item.style.width = "max-content";
    item.style.minWidth = "max-content";
    longest = Math.max(longest, item.getBoundingClientRect().width);
    item.style.width = previousWidth;
    item.style.minWidth = previousMinWidth;
  }
  return longest;
}

function syncSharedMinWidth(): void {
  // Icon-only triggers stay square; only labeled menus share width with items.
  if (!isLabeledTrigger.value) return;
  const menu = menuRef.value;
  const trigger = triggerRef.value;
  if (!menu || !trigger) return;

  const triggerWidth = trigger.getBoundingClientRect().width;
  const itemWidth = longestMenuItemWidth(menu);
  // Menu chrome: horizontal padding/margins around items (~0.5rem each side).
  const menuChrome = 16;
  const next = Math.ceil(Math.max(triggerWidth, itemWidth + menuChrome));
  if (sharedMinWidthPx.value == null || next > sharedMinWidthPx.value) {
    sharedMinWidthPx.value = next;
  }
}

function focusItem(index: number): void {
  const items = getMenuItems();
  if (items.length === 0) return;
  const normalized = ((index % items.length) + items.length) % items.length;
  items[normalized]?.focus();
}

function toggle(): void {
  if (open.value) {
    close();
    return;
  }
  open.value = true;
}

function close(restoreFocus = true): void {
  shouldRestoreFocus = restoreFocus;
  open.value = false;
}

function onDocumentClick(event: Event): void {
  if (!open.value) return;
  const root = rootRef.value;
  if (root && event.target instanceof Node && !root.contains(event.target)) {
    close(false);
  }
}

function onFocusOut(event: FocusEvent): void {
  if (!open.value) return;
  const root = rootRef.value;
  const nextTarget = event.relatedTarget;
  if (root && nextTarget instanceof Node && root.contains(nextTarget)) return;
  close(false);
}

function onKeydown(event: Event): void {
  if (!open.value || !(event instanceof KeyboardEvent)) return;

  if (event.key === "Escape") {
    event.stopPropagation();
    event.preventDefault();
    close();
    return;
  }

  const items = getMenuItems();
  if (items.length === 0) return;
  const activeIndex = items.findIndex((item) => item === document.activeElement);

  if (event.key === "ArrowDown") {
    event.preventDefault();
    focusItem(activeIndex < 0 ? 0 : activeIndex + 1);
  } else if (event.key === "ArrowUp") {
    event.preventDefault();
    focusItem(activeIndex < 0 ? items.length - 1 : activeIndex - 1);
  } else if (event.key === "Home") {
    event.preventDefault();
    focusItem(0);
  } else if (event.key === "End") {
    event.preventDefault();
    focusItem(items.length - 1);
  }
}

function onItemSelect(): void {
  close();
}

const menuId = useId();

watch(open, async (isOpen) => {
  if (isOpen) {
    previouslyFocused =
      document.activeElement instanceof HTMLElement ? document.activeElement : null;
    shouldRestoreFocus = true;
    await nextTick();
    if (!open.value) return;
    syncSharedMinWidth();
    focusItem(0);
    return;
  }
  const restore = shouldRestoreFocus ? (previouslyFocused ?? triggerRef.value) : null;
  previouslyFocused = null;
  shouldRestoreFocus = true;
  if (restore && restore.isConnected) {
    restore.focus();
  }
});

useOpenElementListeners(open, [
  // Capture: drawer panels use @click.stop, which blocks bubble-phase document listeners.
  { target: () => document, type: "click", handler: onDocumentClick, options: true },
  { target: () => document, type: "keydown", handler: onKeydown },
]);

defineExpose({ close });
</script>

<template>
  <div ref="root" class="relative inline-flex" :style="rootStyle" @focusout="onFocusOut">
    <button
      ref="trigger"
      type="button"
      :class="triggerClass"
      aria-haspopup="menu"
      :aria-expanded="open"
      :aria-controls="open ? menuId : undefined"
      :aria-label="props.ariaLabel"
      @click.stop="toggle"
    >
      <span class="inline-flex items-center gap-1.5">
        <slot name="trigger" :open="open" />
        <ChevronIcon v-if="!hasCustomTrigger || isLabeledTrigger" :open="open" />
      </span>
    </button>

    <div
      :id="menuId"
      ref="menu"
      role="menu"
      :aria-hidden="!open"
      :class="[
        'absolute z-20 origin-top rounded-xl border border-surface-border bg-surface-card py-1 shadow-lg transition-all duration-150 ease-out motion-reduce:transition-none',
        isLabeledTrigger ? 'left-0 right-0' : 'right-0 min-w-[10rem]',
        menuPositionClass,
        open
          ? 'translate-y-0 scale-100 opacity-100'
          : 'pointer-events-none invisible -translate-y-1 scale-[0.98] opacity-0',
      ]"
      @click.stop
    >
      <slot :close="onItemSelect" />
    </div>
  </div>
</template>
