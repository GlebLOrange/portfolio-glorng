import { describe, expect, it } from "vitest";

import { projectDiagramKind } from "@/constants/projectArt";

describe("projectDiagramKind", () => {
  it("maps known slugs to inline architecture diagram kinds", () => {
    expect(projectDiagramKind("cookie-auth-csrf")).toBe("cookie-auth-csrf");
    expect(projectDiagramKind("ssrf-safe-fetch")).toBe("ssrf-safe-fetch");
  });

  it("falls back for unknown slugs", () => {
    expect(projectDiagramKind("missing")).toBe("fallback");
  });
});
