/** Shared default focus ring for interactive controls. */
export const FOCUS_RING_DEFAULT = "focus-visible:ring-accent-coral/50";

/** Neutral monochrome surface chip classes (hairline border on surface-grid). */
export const NEUTRAL_CHIP_CLASS =
  "inline-flex items-center rounded-lg border border-surface-border bg-surface-grid px-2.5 py-1 text-surface-light";

/** Standard card surface background classes keyed by surface register. */
export const CARD_SURFACE_CLASS = {
  card: "bg-surface-card",
  subtle: "bg-surface-grid",
  flat: "bg-transparent",
} as const;
