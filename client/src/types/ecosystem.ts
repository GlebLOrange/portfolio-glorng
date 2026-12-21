export type EcosystemDesired = "running" | "stopped";
export type EcosystemProbe = "up" | "down" | "unknown";
export type EcosystemSync = "synced" | "syncing" | "error" | "unknown";

export interface EcosystemServiceStatus {
  id: string;
  name: string;
  desired: EcosystemDesired;
  probe: EcosystemProbe;
  sync: EcosystemSync;
}

export interface EcosystemStatusCounts {
  up: number;
  down: number;
  unknown: number;
  syncing: number;
  error: number;
}

export interface EcosystemStatusResponse {
  available: boolean;
  at: string | null;
  service_count: number;
  counts: EcosystemStatusCounts;
  services: EcosystemServiceStatus[];
}
