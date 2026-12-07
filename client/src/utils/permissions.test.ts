import { describe, expect, it } from "vitest";

import { formatPermissionLabel, SUPERUSER_PERMISSION } from "@/utils/permissions";

describe("formatPermissionLabel", () => {
  it("maps platform superuser to a plain role name", () => {
    expect(formatPermissionLabel(SUPERUSER_PERMISSION)).toBe("Superuser");
  });

  it("pairs tool slug with a readable capability", () => {
    expect(formatPermissionLabel("expenses:write", { expenses: "expenses" })).toBe(
      "expenses · edit",
    );
    expect(formatPermissionLabel("weather:read")).toBe("weather · view");
  });
});
