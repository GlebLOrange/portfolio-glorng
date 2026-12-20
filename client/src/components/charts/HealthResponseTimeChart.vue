<script setup lang="ts">
import {
  CategoryScale,
  Chart as ChartJS,
  Filler,
  Legend,
  LineElement,
  LinearScale,
  PointElement,
  Title,
  Tooltip,
} from "chart.js";
import { computed } from "vue";
import { Line } from "vue-chartjs";

import { resolveChartTheme, withAlpha } from "@/components/charts/chartTheme";
import { colorThemeResolved } from "@/composables/useColorTheme";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler,
);

const props = defineProps<{
  labels: string[];
  values: number[];
}>();

const theme = computed(() => {
  void colorThemeResolved.value;
  return resolveChartTheme();
});

const chartLabel = computed(() =>
  props.labels.length
    ? `Response time line chart across ${props.labels.length} checks`
    : "Response time chart",
);

const chartData = computed(() => {
  const color = theme.value.colors[0];
  return {
    labels: props.labels,
    datasets: [
      {
        label: "Response time (ms)",
        data: props.values,
        borderColor: color,
        backgroundColor: withAlpha(color, 0.2),
        tension: 0.3,
        fill: true,
      },
    ],
  };
});

const chartOptions = computed(() => {
  const { defaults } = theme.value;
  return {
    ...defaults,
    plugins: {
      ...defaults.plugins,
      legend: { display: false },
    },
  };
});
</script>

<template>
  <div class="h-56" role="img" :aria-label="chartLabel">
    <Line :data="chartData" :options="chartOptions" />
  </div>
</template>
