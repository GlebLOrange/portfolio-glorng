import { nextTick, onUnmounted, watch, type Ref, type WatchSource } from "vue";

import { useScrollLock } from "@/composables/useScrollLock";
import { focusEditableField } from "@/utils/focusField";

/** Focusable controls inside an overlay panel (modal / drawer). */
const FOCUSABLE_SELECTOR = [
  "a[href]",
  "area[href]",
  "input:not([disabled])",
  "select:not([disabled])",
  "textarea:not([disabled])",
  "button:not([disabled])",
  "iframe",
  "object",
  "embed",
  '[tabindex]:not([tabindex="-1"])',
  "[contenteditable]",
].join(", ");

/**
 * Return tabbable elements inside `root` for focus trapping.
 */
export function getOverlayFocusableElements(root: HTMLElement): HTMLElement[] {
  return Array.from(root.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (el) => el.tabIndex >= 0,
  );
}

/** Trap Tab/Shift+Tab inside `root` (shared by full overlays and option popovers). */
export function trapTabKeyInRoot(event: KeyboardEvent, root: HTMLElement | null | undefined): void {
  if (event.key !== "Tab" || !root) return;

  const focusables = getOverlayFocusableElements(root);
  if (focusables.length === 0) {
    event.preventDefault();
    return;
  }

  const first = focusables[0];
  const last = focusables[focusables.length - 1];
  const active = document.activeElement;

  if (event.shiftKey) {
    if (active === first || !root.contains(active)) {
      last.focus();
      event.preventDefault();
    }
    return;
  }

  if (active === last || !root.contains(active)) {
    first.focus();
    event.preventDefault();
  }
}

export type OverlayShellOptions = {
  open: WatchSource<boolean>;
  panelRef: Ref<HTMLElement | null>;
  onClose: () => void;
  /** Fallback when no editable field exists (e.g. close button). */
  initialFocusFallback?: Ref<HTMLElement | null> | (() => HTMLElement | null);
};

const inertRefCounts = new Map<HTMLElement, number>();

function backgroundInertTargets(): HTMLElement[] {
  return [
    document.getElementById("site-header"),
    document.getElementById("main-content"),
    document.querySelector("footer"),
  ].filter((el): el is HTMLElement => el instanceof HTMLElement);
}

/** Increment per-element inert refcounts; sets `inert` on 0 → 1. Returns acquired roots. */
export function acquireInert(targets: Array<HTMLElement | null | undefined>): HTMLElement[] {
  const acquired: HTMLElement[] = [];
  for (const el of targets) {
    if (!(el instanceof HTMLElement)) continue;
    const next = (inertRefCounts.get(el) ?? 0) + 1;
    inertRefCounts.set(el, next);
    if (next === 1) el.setAttribute("inert", "");
    acquired.push(el);
  }
  return acquired;
}

/** Decrement per-element inert refcounts; removes `inert` only on 1 → 0. */
export function releaseInert(targets: HTMLElement[]): void {
  for (const el of targets) {
    const prior = inertRefCounts.get(el);
    if (!prior) continue;
    if (prior <= 1) {
      inertRefCounts.delete(el);
      el.removeAttribute("inert");
    } else {
      inertRefCounts.set(el, prior - 1);
    }
  }
}

/**
 * Shared overlay behavior: scroll lock, Escape, Tab trap, return-focus, initial focus, background inert.
 */
export function useOverlayShell(options: OverlayShellOptions): void {
  let returnFocusTarget: HTMLElement | null = null;
  let focusRafId = 0;
  let heldInertRoots: HTMLElement[] = [];

  useScrollLock(options.open);

  function resolveFallback(): HTMLElement | null {
    const fallback = options.initialFocusFallback;
    if (!fallback) return null;
    return typeof fallback === "function" ? fallback() : fallback.value;
  }

  function onKeydown(event: KeyboardEvent): void {
    if (event.key === "Escape") {
      options.onClose();
      return;
    }
    if (event.key === "Tab") trapTabKeyInRoot(event, options.panelRef.value);
  }

  watch(
    options.open,
    async (open) => {
      cancelAnimationFrame(focusRafId);

      if (!open) {
        document.removeEventListener("keydown", onKeydown);
        if (heldInertRoots.length > 0) {
          releaseInert(heldInertRoots);
          heldInertRoots = [];
        }
        await nextTick();
        returnFocusTarget?.focus();
        return;
      }

      returnFocusTarget =
        document.activeElement instanceof HTMLElement ? document.activeElement : null;
      document.addEventListener("keydown", onKeydown);
      if (heldInertRoots.length === 0) {
        heldInertRoots = acquireInert(backgroundInertTargets());
      }
      await nextTick();

      focusRafId = requestAnimationFrame(() => {
        focusEditableField(options.panelRef.value, resolveFallback() ?? options.panelRef.value);
      });
    },
    { immediate: true },
  );

  onUnmounted(() => {
    cancelAnimationFrame(focusRafId);
    document.removeEventListener("keydown", onKeydown);
    if (heldInertRoots.length > 0) {
      releaseInert(heldInertRoots);
      heldInertRoots = [];
    }
  });
}
