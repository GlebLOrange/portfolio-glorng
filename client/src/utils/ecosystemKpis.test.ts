import { describe, expect, it } from "vitest";

import type { EcosystemStatusResponse } from "@/types";
import { mapEcosystemKpis } from "@/utils/ecosystemKpis";

const online: EcosystemStatusResponse = {
  available: true,
  at: "2026-12-21T12:00:00Z",
  service_count: 3,
  counts: { up: 2, down: 1, unknown: 0, syncing: 0, error: 0 },
  services: [],
};

describe("mapEcosystemKpis", () => {
  it("maps available counts onto the four kpi cards", () => {
    expect(mapEcosystemKpis(online)).toEqual([
      { id: "up", label: "up", value: "2" },
      { id: "down", label: "down", value: "1" },
      { id: "unknown", label: "unknown", value: "0" },
      { id: "services", label: "services", value: "3" },
    ]);
  });

  it("shows placeholders when telemetry is offline", () => {
    expect(mapEcosystemKpis(null).every((kpi) => kpi.value === "—")).toBe(true);
  });
});
