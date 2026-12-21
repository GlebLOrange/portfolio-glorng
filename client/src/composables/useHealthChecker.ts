import { computed, ref } from "vue";

import { api } from "@/composables/useApi";
import { useApiAction } from "@/composables/useApiAction";
import { useNotify } from "@/composables/useNotify";
import { usePermissions } from "@/composables/usePermissions";
import { ADMIN_LIST_PAGE_SIZE } from "@/constants/pagination";
import type { HealthHistoryPoint, HealthMonitor, PaginatedList } from "@/types";
import { getApiErrorMessage, isHttpStatus } from "@/types/api";
import { createLatestGuard } from "@/utils/latestGuard";
import { ensureHttpsUrl, isShortenablePublicUrl } from "@/utils/safeUrl";

export type HealthInterval = 1 | 5 | 15 | 60;

export const HEALTH_INTERVALS: HealthInterval[] = [1, 5, 15, 60];

export function useHealthChecker() {
  const { can } = usePermissions();
  const canRead = computed(() => can("health-checker", "read"));
  const canWrite = computed(() => can("health-checker", "write"));

  const monitors = ref<HealthMonitor[]>([]);
  const page = ref(1);
  const total = ref(0);
  const totalPages = ref(0);
  const selectedId = ref<number | null>(null);
  const history = ref<HealthHistoryPoint[]>([]);

  const newUrl = ref("");
  const newLabel = ref("");
  const newInterval = ref<HealthInterval>(5);
  const toolDisabled = ref(false);
  const listLoading = ref(false);
  const { toast } = useNotify();

  const { loading: creating, run: runCreate } = useApiAction();
  const { loading: checking, run: runCheck } = useApiAction();
  const { loading: historyLoading, run: runHistory } = useApiAction();
  const { run: runUpdate } = useApiAction();
  const { run: runDelete } = useApiAction();

  const selected = computed(() => monitors.value.find((m) => m.id === selectedId.value) ?? null);

  const chartLabels = computed(() =>
    history.value.map((p) => {
      const d = new Date(p.checked_at);
      return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    }),
  );

  const chartValues = computed(() =>
    history.value.map((p) => (p.response_ms == null ? 0 : p.response_ms)),
  );

  async function loadMonitors(): Promise<void> {
    if (!canRead.value) return;
    listLoading.value = true;
    // Only auto-pick when we started with no selection (initial load / after delete).
    // If a prior id fell off this page, clear and leave empty so paging does not steal the pane.
    const hadNoSelection = selectedId.value == null;
    try {
      const { data } = await api.get<PaginatedList<HealthMonitor>>("/tools/health-checker", {
        params: { page: page.value, per_page: ADMIN_LIST_PAGE_SIZE },
      });
      toolDisabled.value = false;
      monitors.value = data.items;
      total.value = data.total;
      totalPages.value = data.pages;
      if (selectedId.value != null && !monitors.value.some((m) => m.id === selectedId.value)) {
        selectedId.value = null;
        history.value = [];
      }
      if (hadNoSelection && selectedId.value == null && monitors.value.length > 0) {
        // Fire-and-forget so the list paints while history loads.
        void selectMonitor(monitors.value[0].id);
      }
    } catch (err) {
      if (isHttpStatus(err, 404)) {
        toolDisabled.value = true;
        return;
      }
      toast(getApiErrorMessage(err, "Failed to load monitors"), "error");
    } finally {
      listLoading.value = false;
    }
  }

  const historyGuard = createLatestGuard();

  async function loadHistory(monitorId: number): Promise<void> {
    const token = historyGuard.next();
    const data = await runHistory(
      () =>
        api.get<{ items: HealthHistoryPoint[] }>(`/tools/health-checker/${monitorId}/history`, {
          params: { hours: 24 },
        }),
      { errorFallback: "Failed to load history" },
    );
    if (!historyGuard.isCurrent(token)) return;
    if (data) {
      history.value = data.data.items;
    }
  }

  async function selectMonitor(id: number): Promise<void> {
    selectedId.value = id;
    await loadHistory(id);
  }

  async function createMonitor(): Promise<void> {
    if (!newUrl.value.trim() || !canWrite.value) return;
    const normalizedUrl = ensureHttpsUrl(newUrl.value);
    if (!isShortenablePublicUrl(normalizedUrl)) {
      toast("Enter a valid public http(s) URL", "error");
      return;
    }
    const result = await runCreate(
      () =>
        api.post<HealthMonitor>("/tools/health-checker", {
          url: normalizedUrl,
          label: newLabel.value.trim() || null,
          interval_minutes: newInterval.value,
        }),
      {
        successMessage: "Monitor created",
        errorFallback: "Failed to create monitor",
      },
    );
    if (result) {
      newUrl.value = "";
      newLabel.value = "";
      newInterval.value = 5;
      // Set selectedId before loadMonitors() so it does not auto-select monitors[0] and double-fetch history.
      selectedId.value = result.data.id;
      page.value = 1;
      await loadMonitors();
      await loadHistory(result.data.id);
    }
  }

  async function checkNow(id: number): Promise<void> {
    const result = await runCheck(
      () => api.post<HealthMonitor>(`/tools/health-checker/${id}/check`),
      {
        successMessage: "Check complete",
        errorFallback: "Check failed",
      },
    );
    if (result) {
      const idx = monitors.value.findIndex((m) => m.id === id);
      if (idx !== -1) {
        monitors.value[idx] = result.data;
      }
      if (selectedId.value === id) {
        await loadHistory(id);
      }
    }
  }

  async function toggleEnabled(monitor: HealthMonitor): Promise<void> {
    const result = await runUpdate(
      () =>
        api.patch<HealthMonitor>(`/tools/health-checker/${monitor.id}`, {
          enabled: !monitor.enabled,
        }),
      {
        successMessage: monitor.enabled ? "Paused" : "Resumed",
        errorFallback: "Failed to update monitor",
      },
    );
    if (result) {
      const idx = monitors.value.findIndex((m) => m.id === monitor.id);
      if (idx !== -1) {
        monitors.value[idx] = result.data;
      }
    }
  }

  async function updateInterval(monitor: HealthMonitor, interval: HealthInterval): Promise<void> {
    const result = await runUpdate(
      () =>
        api.patch<HealthMonitor>(`/tools/health-checker/${monitor.id}`, {
          interval_minutes: interval,
        }),
      {
        successMessage: "Interval updated",
        errorFallback: "Failed to update interval",
      },
    );
    if (result) {
      const idx = monitors.value.findIndex((m) => m.id === monitor.id);
      if (idx !== -1) {
        monitors.value[idx] = result.data;
      }
    }
  }

  async function deleteMonitor(id: number): Promise<void> {
    const result = await runDelete(() => api.delete(`/tools/health-checker/${id}`), {
      successMessage: "Monitor deleted",
      errorFallback: "Failed to delete monitor",
    });
    if (result) {
      if (selectedId.value === id) {
        selectedId.value = null;
        history.value = [];
      }
      await loadMonitors();
    }
  }

  function goToPage(nextPage: number): void {
    if (nextPage < 1) return;
    if (totalPages.value > 0 && nextPage > totalPages.value) return;
    page.value = nextPage;
    void loadMonitors();
  }

  return {
    canRead,
    canWrite,
    monitors,
    page,
    total,
    totalPages,
    selectedId,
    selected,
    history,
    chartLabels,
    chartValues,
    newUrl,
    newLabel,
    newInterval,
    toolDisabled,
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
  };
}
