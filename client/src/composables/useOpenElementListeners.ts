import { onBeforeUnmount, watch, type WatchSource } from "vue";

export interface OpenElementListener {
  target: () => EventTarget | null | undefined;
  type: string;
  handler: EventListener;
  options?: boolean | AddEventListenerOptions;
}

/** Attach global DOM listeners only while `open` is true, cleaning up on close or unmount. */
export function useOpenElementListeners(
  open: WatchSource<boolean>,
  listeners: OpenElementListener[],
): void {
  let bound: Array<{
    target: EventTarget;
    type: string;
    handler: EventListener;
    options?: boolean | AddEventListenerOptions;
  }> = [];

  function detach(): void {
    for (const entry of bound) {
      entry.target.removeEventListener(entry.type, entry.handler, entry.options);
    }
    bound = [];
  }

  function attach(): void {
    if (bound.length > 0) return;
    for (const spec of listeners) {
      const target = spec.target();
      if (!target) continue;
      target.addEventListener(spec.type, spec.handler, spec.options);
      bound.push({ target, type: spec.type, handler: spec.handler, options: spec.options });
    }
  }

  watch(
    open,
    (isOpen) => {
      if (isOpen) attach();
      else detach();
    },
    { immediate: true },
  );

  onBeforeUnmount(detach);
}
