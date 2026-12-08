import { describe, expect, it } from "vitest";

import { RESUME_FALLBACK } from "@/constants/resumeFallback";
import { buildGlanceStats, computeYearsExperience } from "@/utils/resumeGlance";

describe("resumeGlance", () => {
  it("computes years of experience from period strings", () => {
    expect(computeYearsExperience(RESUME_FALLBACK.experience)).toBeGreaterThan(0);
  });

  it("builds hiring glance stats from years and shipped systems", () => {
    const stats = buildGlanceStats(RESUME_FALLBACK);
    expect(stats.find((s) => s.label === "Experience")?.value).toMatch(/^\d+\+$/);
    expect(stats.find((s) => s.label === "Experience")?.href).toBe("#experience");
    expect(Number(stats.find((s) => s.label === "Case studies")?.value)).toBeGreaterThan(0);
    expect(stats.find((s) => s.label === "Case studies")?.href).toBe("#case-studies");
    expect(stats.find((s) => s.label === "Availability")).toBeUndefined();
  });
});
