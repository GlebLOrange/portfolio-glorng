<script setup lang="ts">
import { computed, defineAsyncComponent, onMounted } from "vue";

import AdminListFooter from "@/components/admin/AdminListFooter.vue";
import AdminListSkeleton from "@/components/admin/AdminListSkeleton.vue";
import PageShell from "@/components/layout/PageShell.vue";
import ChevronIcon from "@/components/icons/ChevronIcon.vue";
import RefreshIcon from "@/components/icons/RefreshIcon.vue";
import BaseInput from "@/components/ui/BaseInput.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import EmptyState from "@/components/ui/EmptyState.vue";
import ToolbarPillButton from "@/components/ui/ToolbarPillButton.vue";
import { Card } from "@/components/ui/card";
import { httpStatusClass } from "@/constants/httpStatusColors";
import {
  HEALTH_INTERVALS,
  useHealthChecker,
  type HealthInterval,
} from "@/composables/useHealthChecker";
import { formatDate } from "@/utils/format";

const HealthResponseTimeChart = defineAsyncComponent(
  () => import("@/components/charts/HealthResponseTimeChart.vue"),
);

const {
  canRead,
  canWrite,
  monitors,
  page,
  total,
  totalPages,
  selectedId,
  selected,
  chartLabels,
  chartValues,
  newUrl,
  newInterval,
  listLoading,
  creating,
  checking,
  historyLoading,
  loadMonitors,
  selectMonitor,
  createMonitor,
  checkNow,
  toggleEnabled,
  updateInterval,
  deleteMonitor,
  goToPage,
  toolDisabled,
} = useHealthChecker();

const hasNextPage = computed(() => page.value < totalPages.value);
const hasPreviousPage = computed(() => page.value > 1);
const canCreate = computed(() => Boolean(newUrl.value.trim()) && canWrite.value && !creating.value);

function sslDaysLeft(iso: string | null): string {
  if (!iso) return "n/a";
  const expires = new Date(iso).getTime();
  if (Number.isNaN(expires)) return "n/a";
  const days = Math.floor((expires - Date.now()) / (1000 * 60 * 60 * 24));
  if (days < 0) return `expired ${Math.abs(days)}d ago`;
  return `${days}d left`;
}

function formatMs(ms: number | null): string {
  if (ms == null) return "—";
  return `${Math.round(ms)} ms`;
}

/** Latency plus last-checked time when both exist. */
function formatLatencyChecked(ms: number | null, checkedAt: string | null): string {
  const latency = formatMs(ms);
  if (!checkedAt) return latency;
  return `${latency} · ${formatDate(checkedAt)}`;
}

onMounted(() => {
  void loadMonitors();
});
</script>

<template>
  <PageShell
    title="health checker"
    :breadcrumbs="[{ label: 'tools', to: '/tools' }, { label: 'health checker' }]"
    back-to="/tools"
    body-width="column"
    description="Monitor URLs on a schedule — status history stays on this server."
  >
    <p
      v-if="toolDisabled"
      class="mb-4 rounded-lg border border-surface-border bg-surface-card px-3 py-2 text-sm text-surface-sage"
      role="status"
    >
      This tool is turned off on this server.
    </p>
    <template v-else>
      <div v-if="canWrite" class="page-tool-actions">
        <form
          class="flex w-full min-w-0 flex-wrap items-end justify-between gap-2"
          @submit.prevent="createMonitor"
        >
          <BaseInput
            v-model="newUrl"
            class="min-w-0 flex-1"
            compact
            label="url"
            tip="example.com or https://…"
          />
          <BaseSelect v-model="newInterval" class="w-auto shrink-0" compact label="interval">
            <option v-for="mins in HEALTH_INTERVALS" :key="mins" :value="mins">
              every {{ mins }}m
            </option>
          </BaseSelect>
          <ToolbarPillButton
            action="add"
            type="submit"
            class="w-auto shrink-0"
            :disabled="!canCreate"
          >
            {{ creating ? "adding…" : "add" }}
          </ToolbarPillButton>
        </form>
      </div>

      <p v-else-if="!canRead" class="text-sm text-surface-muted">
        You need health-checker access to use this tool.
      </p>

      <div v-if="canRead" class="grid min-w-0 gap-6 lg:grid-cols-2">
        <div class="min-w-0">
          <AdminListSkeleton v-if="listLoading" label="loading monitors" />

          <template v-else>
            <AdminListFooter
              v-if="monitors.length > 0"
              placement="top"
              :total="total"
              :page="page"
              :total-pages="totalPages"
              :has-next-page="hasNextPage"
              :has-previous-page="hasPreviousPage"
              :loading="listLoading"
              item-label="monitors"
              aria-label="monitors pagination"
              @first="goToPage(1)"
              @prev="goToPage(page - 1)"
              @next="goToPage(page + 1)"
              @last="goToPage(totalPages)"
            />
            <ul v-if="monitors.length > 0" class="divide-y divide-surface-border">
              <li
                v-for="monitor in monitors"
                :key="monitor.id"
                v-memo="[monitor, selectedId === monitor.id]"
                class="flex min-w-0 items-stretch gap-3 py-3"
              >
                <button
                  type="button"
                  class="flex min-w-0 flex-1 items-center gap-1.5 self-stretch rounded-lg border text-left outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
                  :class="
                    selectedId === monitor.id
                      ? 'border-accent-coral/40 bg-accent-coral/10 -mx-2 px-2'
                      : 'border-transparent'
                  "
                  :aria-pressed="selectedId === monitor.id"
                  @click="selectMonitor(monitor.id)"
                >
                  <ChevronIcon direction="right" class-name="size-3.5 shrink-0" />
                  <div class="min-w-0 flex-1">
                    <div class="truncate text-sm font-medium text-surface-light">
                      {{ monitor.label || monitor.url }}
                    </div>
                    <div v-if="monitor.label" class="truncate text-xs text-surface-muted">
                      {{ monitor.url }}
                    </div>
                    <div class="mt-1 flex flex-wrap items-center gap-2 text-xs">
                      <span
                        v-if="monitor.last_status_code != null"
                        :class="httpStatusClass(monitor.last_status_code)"
                        class="rounded px-1.5 py-0.5 font-mono"
                      >
                        {{ monitor.last_status_code }}
                      </span>
                      <span
                        :class="
                          monitor.last_ok
                            ? 'text-status-success'
                            : monitor.last_ok === false
                              ? 'text-status-error'
                              : 'text-surface-muted'
                        "
                      >
                        {{
                          monitor.last_ok === true
                            ? "up"
                            : monitor.last_ok === false
                              ? "down"
                              : "pending"
                        }}
                      </span>
                      <span class="text-surface-muted">
                        {{
                          formatLatencyChecked(monitor.last_response_ms, monitor.last_checked_at)
                        }}
                      </span>
                      <span v-if="!monitor.enabled" class="text-surface-muted"> paused </span>
                    </div>
                  </div>
                </button>
                <div v-if="canWrite" class="flex shrink-0 flex-col gap-1">
                  <ToolbarPillButton
                    action="create"
                    :icon="false"
                    type="button"
                    class="!px-2 !text-xs gap-1"
                    @click="toggleEnabled(monitor)"
                  >
                    <RefreshIcon class-name="size-3 shrink-0" />
                    {{ monitor.enabled ? "pause" : "resume" }}
                  </ToolbarPillButton>
                  <ToolbarPillButton
                    action="delete"
                    type="button"
                    class="!px-2 !text-xs"
                    @click="deleteMonitor(monitor.id)"
                  >
                    delete
                  </ToolbarPillButton>
                </div>
              </li>
            </ul>

            <EmptyState v-else> no monitors yet. add a URL above to start checking. </EmptyState>
          </template>
        </div>

        <div v-if="selected" class="min-w-0">
          <Card class="w-full space-y-6">
            <h2 class="break-all text-lg font-medium leading-snug text-surface-light">
              {{ selected.label || selected.url }}
            </h2>

            <dl class="grid grid-cols-2 gap-x-6 gap-y-4">
              <div class="space-y-1.5">
                <dt class="text-xs text-surface-mid">HTTP status</dt>
                <dd class="text-sm text-surface-light">
                  <span
                    v-if="selected.last_status_code != null"
                    :class="httpStatusClass(selected.last_status_code)"
                    class="rounded px-1.5 py-0.5 font-data text-xs"
                  >
                    {{ selected.last_status_code }}
                  </span>
                  <span v-else class="text-surface-mid">—</span>
                </dd>
              </div>
              <div class="space-y-1.5">
                <dt class="text-xs text-surface-mid">response time</dt>
                <dd class="font-data text-sm text-surface-light">
                  {{ formatMs(selected.last_response_ms) }}
                </dd>
              </div>
              <div class="space-y-1.5">
                <dt class="text-xs text-surface-mid">uptime</dt>
                <dd class="font-data text-sm text-surface-light">
                  {{ selected.uptime_percent != null ? `${selected.uptime_percent}%` : "—" }}
                </dd>
              </div>
              <div class="space-y-1.5">
                <dt class="text-xs text-surface-mid">SSL expiry</dt>
                <dd class="font-data text-sm text-surface-light">
                  {{ sslDaysLeft(selected.ssl_expires_at) }}
                </dd>
              </div>
              <div class="space-y-1.5">
                <dt class="text-xs text-surface-mid">last checked</dt>
                <dd class="font-data text-sm text-surface-light">
                  {{ selected.last_checked_at ? formatDate(selected.last_checked_at) : "—" }}
                </dd>
              </div>
            </dl>

            <p
              v-if="selected.last_error"
              class="rounded-lg border border-status-error/35 bg-status-error/10 px-3 py-2 text-sm text-status-error"
              role="status"
            >
              {{ selected.last_error }}
            </p>

            <div class="space-y-2">
              <h3 class="text-xs font-medium text-surface-mid">DNS</h3>
              <ul
                v-if="selected.dns.length"
                class="space-y-1.5 font-data text-sm leading-relaxed text-surface-light"
              >
                <li v-for="(rec, i) in selected.dns" :key="`${rec.family}-${rec.address}-${i}`">
                  {{ rec.family }} {{ rec.address }}
                </li>
              </ul>
              <p v-else class="text-sm text-surface-mid">no records</p>
            </div>

            <div v-if="canWrite" class="flex flex-wrap items-end gap-2">
              <ToolbarPillButton
                action="save"
                type="button"
                :disabled="checking"
                @click="checkNow(selected.id)"
              >
                {{ checking ? "checking…" : "check now" }}
              </ToolbarPillButton>
              <BaseSelect
                class="w-auto shrink-0"
                :model-value="selected.interval_minutes"
                label="interval"
                @update:model-value="updateInterval(selected, Number($event) as HealthInterval)"
              >
                <option v-for="mins in HEALTH_INTERVALS" :key="mins" :value="mins">
                  every {{ mins }}m
                </option>
              </BaseSelect>
            </div>

            <div class="space-y-3">
              <h3 class="text-xs font-medium text-surface-mid">response time (24h)</h3>
              <AdminListSkeleton v-if="historyLoading" label="loading history" />
              <template v-else-if="chartValues.length > 0">
                <HealthResponseTimeChart :labels="chartLabels" :values="chartValues" />
                <details class="rounded-lg border border-surface-border px-3 py-2 text-xs">
                  <summary
                    class="cursor-pointer text-surface-mid focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent-coral/50"
                  >
                    view data table
                  </summary>
                  <table class="mt-2 w-full text-left">
                    <thead>
                      <tr class="border-b border-surface-border text-surface-muted">
                        <th scope="col" class="py-1 pr-3 font-medium">time</th>
                        <th scope="col" class="py-1 font-medium">response (ms)</th>
                      </tr>
                    </thead>
                    <tbody class="font-data text-surface-light">
                      <tr
                        v-for="(label, idx) in chartLabels"
                        :key="`${idx}:${label}`"
                        class="border-b border-surface-border/40 last:border-0"
                      >
                        <td class="py-1 pr-3">{{ label }}</td>
                        <td class="py-1">{{ chartValues[idx] }}</td>
                      </tr>
                    </tbody>
                  </table>
                </details>
              </template>
              <EmptyState v-else>no history yet</EmptyState>
            </div>
          </Card>
        </div>

        <EmptyState v-else-if="monitors.length > 0" class="lg:col-start-2">
          select a monitor to see details and history
        </EmptyState>
      </div>
    </template>
  </PageShell>
</template>
