<script setup lang="ts">
import { ref } from "vue";

interface KpiItem {
  id: string;
  label: string;
  value: string;
  delta: string;
  status: "ok" | "warn" | "idle";
}

interface LogEntry {
  id: string;
  timestamp: string;
  service: string;
  level: "INFO" | "WARN" | "ERROR";
  message: string;
}

const kpis = ref<KpiItem[]>([
  {
    id: "containers",
    label: "Active Containers",
    value: "14 / 16",
    delta: "+2 today",
    status: "ok",
  },
  { id: "cpu", label: "Avg CPU Load", value: "28.4%", delta: "-4.1% vs 1h", status: "ok" },
  { id: "memory", label: "Memory Usage", value: "6.2 GB", delta: "77% allocated", status: "warn" },
  { id: "uptime", label: "Cluster Uptime", value: "42d 18h", delta: "No restarts", status: "idle" },
]);

const sideItems = ref([
  { id: "1", name: "nginx-proxy", status: "healthy", port: "80, 443" },
  { id: "2", name: "fastapi-core", status: "healthy", port: "8000" },
  { id: "3", name: "postgres-16", status: "healthy", port: "5432" },
  { id: "4", name: "redis-cache", status: "degraded", port: "6379" },
  { id: "5", name: "celery-worker", status: "healthy", port: "internal" },
]);

const logs = ref<LogEntry[]>([
  {
    id: "l1",
    timestamp: "16:58:12",
    service: "fastapi-core",
    level: "INFO",
    message: "GET /api/v1/health 200 OK (4ms)",
  },
  {
    id: "l2",
    timestamp: "16:57:45",
    service: "redis-cache",
    level: "WARN",
    message: "High memory fragmentation ratio: 1.48",
  },
  {
    id: "l3",
    timestamp: "16:56:03",
    service: "celery-worker",
    level: "INFO",
    message: "Task sync_calendar completed in 312ms",
  },
  {
    id: "l4",
    timestamp: "16:54:19",
    service: "nginx-proxy",
    level: "ERROR",
    message: "Upstream timeout on /api/v1/metrics (504)",
  },
  {
    id: "l5",
    timestamp: "16:52:01",
    service: "postgres-16",
    level: "INFO",
    message: "Checkpoint complete: wrote 42 buffers",
  },
]);

const levelClass: Record<LogEntry["level"], string> = {
  INFO: "bg-gray-100 text-gray-700",
  WARN: "bg-orange-50 text-orange-700 border border-orange-200",
  ERROR: "bg-red-50 text-red-700 border border-red-200",
};

const statusDot: Record<KpiItem["status"], string> = {
  ok: "bg-emerald-500",
  warn: "bg-orange-400",
  idle: "bg-gray-300",
};
</script>

<template>
  <div class="min-h-screen bg-gray-50 text-gray-900 font-sans antialiased">
    <!-- Outer container constrains ultra-wide monitors -->
    <div class="mx-auto max-w-[1600px] p-4 sm:p-6">
      <!-- Top Header -->
      <header class="mb-6 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 class="text-xl font-semibold tracking-tight text-gray-900">System Overview</h1>
          <p class="text-sm text-gray-500">
            Live service status, resource metrics, and recent logs.
          </p>
        </div>
        <div class="flex items-center gap-2 font-mono text-xs text-gray-500">
          <span class="inline-block h-2 w-2 rounded-full bg-emerald-500" />
          Updated just now
        </div>
      </header>

      <!-- Main 12-column responsive grid -->
      <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-12 grid-flow-row-dense">
        <!-- Row 1: 4 KPI Cards (3 cols each on lg) -->
        <article
          v-for="kpi in kpis"
          :key="kpi.id"
          class="flex min-h-[120px] flex-col justify-between rounded-xl border border-gray-200 bg-white p-5 transition-colors hover:border-orange-200 lg:col-span-3"
        >
          <div class="flex items-center justify-between">
            <span class="text-sm font-medium text-gray-500">{{ kpi.label }}</span>
            <span :class="['h-2 w-2 rounded-full', statusDot[kpi.status]]" />
          </div>
          <div class="mt-3 flex items-baseline justify-between gap-2">
            <span class="font-mono text-2xl font-semibold tracking-tight text-gray-900 sm:text-3xl">
              {{ kpi.value }}
            </span>
            <span class="font-mono text-xs text-gray-500">{{ kpi.delta }}</span>
          </div>
        </article>

        <!-- Row 2 (Left): Primary Chart Slot (8 cols on lg) -->
        <section
          class="flex flex-col rounded-xl border border-gray-200 bg-white p-5 sm:col-span-2 lg:col-span-8 lg:min-h-[340px]"
        >
          <div class="mb-4 flex items-center justify-between">
            <div>
              <h2 class="text-sm font-semibold text-gray-900">Throughput &amp; Latency</h2>
              <p class="text-xs text-gray-500">Requests per second (last 24h)</p>
            </div>
            <span
              class="rounded-md bg-orange-50 px-2 py-1 font-mono text-xs font-medium text-orange-700"
            >
              24h
            </span>
          </div>

          <!-- Chart slot with controlled aspect ratio so it never collapses or over-stretches -->
          <div
            class="relative flex flex-1 items-center justify-center rounded-lg border border-dashed border-gray-200 bg-gray-50 aspect-[16/9] lg:aspect-auto lg:min-h-[240px]"
          >
            <slot name="chart">
              <p class="font-mono text-xs text-gray-400">
                Mount chart library here (e.g., ECharts / Chart.js / Unovis)
              </p>
            </slot>
          </div>
        </section>

        <!-- Row 2 (Right): Side Panel (4 cols on lg, matches chart height) -->
        <aside
          class="flex flex-col rounded-xl border border-gray-200 bg-white p-5 sm:col-span-2 lg:col-span-4 lg:min-h-[340px]"
        >
          <div class="mb-4 flex items-center justify-between">
            <h2 class="text-sm font-semibold text-gray-900">Services</h2>
            <span class="font-mono text-xs text-gray-500">{{ sideItems.length }} total</span>
          </div>

          <ul class="flex-1 divide-y divide-gray-100 overflow-y-auto">
            <li
              v-for="item in sideItems"
              :key="item.id"
              class="flex items-center justify-between py-2.5 text-sm"
            >
              <div class="flex items-center gap-2.5">
                <span
                  :class="[
                    'h-2 w-2 rounded-full',
                    item.status === 'healthy' ? 'bg-emerald-500' : 'bg-orange-400',
                  ]"
                />
                <span class="font-mono text-xs font-medium text-gray-800">{{ item.name }}</span>
              </div>
              <span class="font-mono text-xs text-gray-400">{{ item.port }}</span>
            </li>
          </ul>
        </aside>

        <!-- Row 3: Full-Width Log Table (12 cols on lg) -->
        <section
          class="rounded-xl border border-gray-200 bg-white p-5 sm:col-span-2 lg:col-span-12"
        >
          <div class="mb-4 flex items-center justify-between">
            <h2 class="text-sm font-semibold text-gray-900">Recent Logs</h2>
            <span class="font-mono text-xs text-gray-500">Tail: {{ logs.length }} lines</span>
          </div>

          <!-- overflow-x-auto prevents wide tables from breaking the CSS Grid track -->
          <div class="overflow-x-auto">
            <table class="w-full min-w-[640px] text-left text-sm">
              <thead>
                <tr class="border-b border-gray-200 font-mono text-xs uppercase text-gray-400">
                  <th class="pb-2.5 pr-4 font-medium">Time</th>
                  <th class="pb-2.5 pr-4 font-medium">Service</th>
                  <th class="pb-2.5 pr-4 font-medium">Level</th>
                  <th class="pb-2.5 font-medium">Message</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-gray-100 font-mono text-xs">
                <tr v-for="log in logs" :key="log.id" class="transition-colors hover:bg-gray-50">
                  <td class="whitespace-nowrap py-2.5 pr-4 text-gray-500">{{ log.timestamp }}</td>
                  <td class="whitespace-nowrap py-2.5 pr-4 font-medium text-gray-800">
                    {{ log.service }}
                  </td>
                  <td class="whitespace-nowrap py-2.5 pr-4">
                    <span
                      :class="[
                        'rounded px-1.5 py-0.5 text-[11px] font-medium',
                        levelClass[log.level],
                      ]"
                    >
                      {{ log.level }}
                    </span>
                  </td>
                  <td class="py-2.5 text-gray-700">{{ log.message }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>
