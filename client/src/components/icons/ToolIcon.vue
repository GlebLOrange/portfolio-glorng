<script setup lang="ts">
import { computed, nextTick, onMounted, useTemplateRef, watch, type Component } from "vue";

import { iconFitTransform } from "@/components/icons/iconFit";
import AdminGlyph from "@/components/icons/glyphs/AdminGlyph.vue";
import AiChatGlyph from "@/components/icons/glyphs/AiChatGlyph.vue";
import ApiDocsGlyph from "@/components/icons/glyphs/ApiDocsGlyph.vue";
import AppLogsGlyph from "@/components/icons/glyphs/AppLogsGlyph.vue";
import AuditGlyph from "@/components/icons/glyphs/AuditGlyph.vue";
import CalculatorGlyph from "@/components/icons/glyphs/CalculatorGlyph.vue";
import DataExtractGlyph from "@/components/icons/glyphs/DataExtractGlyph.vue";
import DbMaintenanceGlyph from "@/components/icons/glyphs/DbMaintenanceGlyph.vue";
import EmailGlyph from "@/components/icons/glyphs/EmailGlyph.vue";
import ExpensesGlyph from "@/components/icons/glyphs/ExpensesGlyph.vue";
import FeedbackGlyph from "@/components/icons/glyphs/FeedbackGlyph.vue";
import FileShareGlyph from "@/components/icons/glyphs/FileShareGlyph.vue";
import HealthCheckerGlyph from "@/components/icons/glyphs/HealthCheckerGlyph.vue";
import LocationGlyph from "@/components/icons/glyphs/LocationGlyph.vue";
import NewsGlyph from "@/components/icons/glyphs/NewsGlyph.vue";
import NewsSourcesGlyph from "@/components/icons/glyphs/NewsSourcesGlyph.vue";
import PasswordGeneratorGlyph from "@/components/icons/glyphs/PasswordGeneratorGlyph.vue";
import QrGeneratorGlyph from "@/components/icons/glyphs/QrGeneratorGlyph.vue";
import RecipesGlyph from "@/components/icons/glyphs/RecipesGlyph.vue";
import SearchGlyph from "@/components/icons/glyphs/SearchGlyph.vue";
import SettingsGlyph from "@/components/icons/glyphs/SettingsGlyph.vue";
import SyncGlyph from "@/components/icons/glyphs/SyncGlyph.vue";
import TemplateCardsGlyph from "@/components/icons/glyphs/TemplateCardsGlyph.vue";
import ToolsGlyph from "@/components/icons/glyphs/ToolsGlyph.vue";
import UnitConverterGlyph from "@/components/icons/glyphs/UnitConverterGlyph.vue";
import UrlShortenerGlyph from "@/components/icons/glyphs/UrlShortenerGlyph.vue";
import UsersGlyph from "@/components/icons/glyphs/UsersGlyph.vue";
import WeatherGlyph from "@/components/icons/glyphs/WeatherGlyph.vue";

/**
 * Monoline catalog icons for admin/tools tiles.
 * Mapped by platform service slug; unknown slugs get a plain square.
 */
const props = defineProps<{
  slug: string;
}>();

const GLYPH_BY_SLUG: Record<string, Component> = {
  tools: ToolsGlyph,
  admin: AdminGlyph,
  settings: SettingsGlyph,
  email: EmailGlyph,
  expenses: ExpensesGlyph,
  recipes: RecipesGlyph,
  news: NewsGlyph,
  "file-share": FileShareGlyph,
  "url-shortener": UrlShortenerGlyph,
  calculator: CalculatorGlyph,
  "password-generator": PasswordGeneratorGlyph,
  "qr-generator": QrGeneratorGlyph,
  "template-cards": TemplateCardsGlyph,
  "unit-converter": UnitConverterGlyph,
  weather: WeatherGlyph,
  "ai-chat": AiChatGlyph,
  "data-extract": DataExtractGlyph,
  "health-checker": HealthCheckerGlyph,
  feedback: FeedbackGlyph,
  "news-sources": NewsSourcesGlyph,
  audit: AuditGlyph,
  "app-logs": AppLogsGlyph,
  search: SearchGlyph,
  "api-docs": ApiDocsGlyph,
  users: UsersGlyph,
  "db-maintenance": DbMaintenanceGlyph,
  sync: SyncGlyph,
  location: LocationGlyph,
};

const glyphComponent = computed(() => GLYPH_BY_SLUG[props.slug]);

const glyph = useTemplateRef<SVGGElement>("glyph");

function fitGlyph(): void {
  const el = glyph.value;
  if (!el) return;
  try {
    const transform = iconFitTransform(el.getBBox());
    if (transform) el.setAttribute("transform", transform);
    else el.removeAttribute("transform");
  } catch {
    // ponytail: happy-dom has no SVG layout, so getBBox throws. The browser still fits.
  }
}

onMounted(fitGlyph);
watch(
  () => props.slug,
  () => {
    void nextTick(fitGlyph);
  },
);
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    class="tool-icon"
    aria-hidden="true"
  >
    <g ref="glyph">
      <component :is="glyphComponent" v-if="glyphComponent" />
      <rect v-else data-icon="fallback" x="5" y="5" width="14" height="14" rx="2" />
    </g>
  </svg>
</template>

<style scoped>
.tool-icon :deep(*) {
  vector-effect: non-scaling-stroke;
}
</style>
