import { WEATHER_ROUTE_NAME } from "@/constants/weather";

export type SmallToolTab = {
  id: string;
  label: string;
  to: string;
  name: string;
};

/** Utils catalog pills on /tools — each opens a standalone PageShell page. */
export const SMALL_TOOL_TABS: readonly SmallToolTab[] = [
  { id: "weather", label: "weather", to: "/weather", name: WEATHER_ROUTE_NAME },
  { id: "calculator", label: "calculator", to: "/calculator", name: "calculator" },
  {
    id: "password-generator",
    label: "password generator",
    to: "/password-generator",
    name: "password-generator",
  },
  { id: "qr-generator", label: "qr generator", to: "/qr-generator", name: "qr-generator" },
  { id: "url-shortener", label: "url shortener", to: "/shortener", name: "shortener" },
] as const;

/** Slugs listed as utils pills on /tools. */
export const SMALL_TOOL_TAB_SLUGS = new Set(SMALL_TOOL_TABS.map((tab) => tab.id));

const PUBLIC_SMALL_TOOL_IDS = new Set([
  "weather",
  "calculator",
  "password-generator",
  "qr-generator",
  "url-shortener",
]);

/** Tabs a visitor can open. */
export function visibleSmallToolTabs(): SmallToolTab[] {
  return SMALL_TOOL_TABS.filter((tab) => PUBLIC_SMALL_TOOL_IDS.has(tab.id));
}
