import type { PlatformService } from "@/platform/services";

/** Tools-page-only section ids — not PlatformService.category. */
export const TOOLS_PAGE_GROUP_ORDER = ["utils", "content", "server"] as const;

export type ToolsPageGroupId = (typeof TOOLS_PAGE_GROUP_ORDER)[number];

export const TOOLS_PAGE_GROUP_LABELS: Record<ToolsPageGroupId, string> = {
  utils: "utilities",
  content: "content",
  server: "server",
};

/** Capability extras that show a "yours" chip on /tools. */
const YOURS_CHIP_SLUGS = new Set(["expenses", "file-share", "data-extract"]);

/**
 * Group mapping for /tools sections.
 * Public utilities, content showcases, and (superuser-only) server tools.
 */
const SLUG_TO_GROUP: Record<string, ToolsPageGroupId> = {
  calculator: "utils",
  "password-generator": "utils",
  "qr-generator": "utils",
  weather: "utils",
  "url-shortener": "utils",
  "file-share": "utils",
  "data-extract": "utils",
  email: "utils",
  "ai-chat": "utils",
  recipes: "content",
  news: "content",
  reviews: "content",
  expenses: "content",
  "news-sources": "content",
  "health-checker": "server",
  "db-maintenance": "server",
  search: "server",
  feedback: "server",
  "api-docs": "server",
  audit: "server",
  "app-logs": "server",
};

/** Stable order within each tools-page section (matches Wave 1 → 4 rollout priority). */
const SLUG_ORDER: Record<string, number> = {
  calculator: 0,
  "password-generator": 1,
  "qr-generator": 2,
  weather: 3,
  "url-shortener": 4,
  "file-share": 5,
  "data-extract": 6,
  email: 7,
  "ai-chat": 8,
  recipes: 0,
  news: 1,
  reviews: 2,
  expenses: 3,
  "news-sources": 4,
  "health-checker": 0,
  "db-maintenance": 1,
  search: 2,
  feedback: 3,
  "api-docs": 4,
  audit: 5,
  "app-logs": 6,
};

export type ToolsPageSection = {
  category: ToolsPageGroupId;
  label: string;
  services: PlatformService[];
};

export function toolsPageGroupForSlug(slug: string): ToolsPageGroupId | undefined {
  return SLUG_TO_GROUP[slug];
}

/** Private capability extras get a subtle "yours" badge; public showcase tools need no redundant chip. */
export function toolsPageChipForSlug(slug: string): "yours" | undefined {
  if (YOURS_CHIP_SLUGS.has(slug)) return "yours";
  return undefined;
}

/**
 * Group services for /tools only. Does not change PlatformService.category
 * or admin hub grouping via groupServicesByCategory.
 */
export function groupServicesForToolsPage(services: PlatformService[]): ToolsPageSection[] {
  const grouped = new Map<ToolsPageGroupId, PlatformService[]>();
  const seen = new Set<string>();
  for (const svc of services) {
    if (seen.has(svc.slug)) continue;
    seen.add(svc.slug);
    const group = SLUG_TO_GROUP[svc.slug];
    if (!group) continue;
    const list = grouped.get(group) ?? [];
    list.push(svc);
    grouped.set(group, list);
  }
  return TOOLS_PAGE_GROUP_ORDER.filter((id) => grouped.has(id)).map((id) => ({
    category: id,
    label: TOOLS_PAGE_GROUP_LABELS[id],
    services: (grouped.get(id) ?? []).sort(
      (a, b) => (SLUG_ORDER[a.slug] ?? 99) - (SLUG_ORDER[b.slug] ?? 99),
    ),
  }));
}
