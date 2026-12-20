<script setup lang="ts">
import { ArcElement, Chart as ChartJS, Legend, Tooltip } from "chart.js";
import { computed } from "vue";
import { Doughnut } from "vue-chartjs";

import { CHART_FONT_FAMILY, resolveChartTheme } from "@/components/charts/chartTheme";
import { colorThemeResolved } from "@/composables/useColorTheme";

ChartJS.register(ArcElement, Tooltip, Legend);

const props = defineProps<{
  labels: string[];
  values: number[];
}>();

const theme = computed(() => {
  void colorThemeResolved.value;
  return resolveChartTheme();
});

const chartData = computed(() => {
  const { colors, background } = theme.value;
  return {
    labels: props.labels,
    datasets: [
      {
        data: props.values,
        backgroundColor: props.labels.map((_, i) => colors[i % colors.length]),
        borderColor: background,
        borderWidth: 2,
      },
    ],
  };
});

const chartLabel = computed(() =>
  props.labels.length
    ? `Doughnut chart across ${props.labels.length} categories`
    : "Doughnut chart",
);

const chartOptions = computed(() => {
  const { text } = theme.value;
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "right" as const,
        labels: {
          color: text,
          font: { family: CHART_FONT_FAMILY, size: 10 },
        },
      },
    },
  };
});
</script>

<template>
  <div class="h-56" role="img" :aria-label="chartLabel">
    <Doughnut :data="chartData" :options="chartOptions" />
  </div>
</template>
