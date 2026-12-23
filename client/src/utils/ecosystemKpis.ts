import type { EcosystemStatusResponse } from "@/types";

export type EcosystemKpiId = "up" | "down" | "unknown" | "services";

export interface EcosystemKpi {
  id: EcosystemKpiId;
  label: string;
  value: string;
}

/** Map sanitized ecosystem counts into dashboard KPI cards. */
export function mapEcosystemKpis(data: EcosystemStatusResponse | null): EcosystemKpi[] {
  const counts = data?.available ? data.counts : null;
  const total = data?.available ? data.service_count : 0;
  return [
    { id: "up", label: "up", value: counts ? String(counts.up) : "—" },
    { id: "down", label: "down", value: counts ? String(counts.down) : "—" },
    { id: "unknown", label: "unknown", value: counts ? String(counts.unknown) : "—" },
    { id: "services", label: "services", value: data?.available ? String(total) : "—" },
  ];
}
