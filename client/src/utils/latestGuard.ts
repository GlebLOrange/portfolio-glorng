export interface LatestGuard {
  /** Reserve a new request token; invalidates any prior in-flight token. */
  next: () => number;
  /** True only when `token` is still the most recently issued token. */
  isCurrent: (token: number) => boolean;
  /** Invalidate all currently active tokens (e.g. on unmount or logout). */
  invalidate: () => void;
}

/** Monotonic generation guard for preventing stale async responses from overwriting newer state. */
export function createLatestGuard(): LatestGuard {
  let current = 0;
  return {
    next() {
      current += 1;
      return current;
    },
    isCurrent(token: number) {
      return token === current;
    },
    invalidate() {
      current += 1;
    },
  };
}
