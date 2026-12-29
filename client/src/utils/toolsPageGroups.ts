import type { PlatformService } from "@/platform/services";

/** Tools-page-only section ids — not PlatformService.category. */
export const TOOLS_PAGE_GROUP_ORDER = ["utils", "content", "server"] as const;

export type ToolsPageGroupId = (typeof TOOLS_PAGE_GROUP_ORDER)[number];

export const TOOLS_PAGE_GROUP_LABELS: Record<ToolsPageGroupId, string> = {
  utils: "utilities",
  content: "content",
  server: "server",
};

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
  news: "content",
  reviews: "content",
  "news-sources": "content",
  "db-maintenance": "server",
  search: "server",
  feedback: "server",
  "api-docs": "server",
  audit: "server",
  "app-logs": "server",
};

/** Stable order within each tools-page section. */
const SLUG_ORDER: Record<string, number> = {
  calculator: 0,
  "password-generator": 1,
  "qr-generator": 2,
  weather: 3,
  "url-shortener": 4,
  news: 0,
  reviews: 1,
  "news-sources": 2,
  "db-maintenance": 0,
  search: 1,
  feedback: 2,
  "api-docs": 3,
  audit: 4,
  "app-logs": 5,
};

export type ToolsPageSection = {
  category: ToolsPageGroupId;
  label: string;
  services: PlatformService[];
};

export function toolsPageGroupForSlug(slug: string): ToolsPageGroupId | undefined {
  return SLUG_TO_GROUP[slug];
}

/** Public showcase tools need no redundant chip. */
export function toolsPageChipForSlug(_slug: string): "yours" | undefined {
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
