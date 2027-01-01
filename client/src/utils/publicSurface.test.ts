import { describe, expect, it } from "vitest";

import { isResumeAllowedPath, managedRouteToolSlug } from "@/utils/publicSurface";

describe("isResumeAllowedPath", () => {
  it("allows home and privacy only", () => {
    expect(isResumeAllowedPath("/")).toBe(true);
    expect(isResumeAllowedPath("/privacy")).toBe(true);
    expect(isResumeAllowedPath("/news")).toBe(false);
    expect(isResumeAllowedPath("/tools")).toBe(false);
    expect(isResumeAllowedPath("/login")).toBe(false);
  });
});

describe("managedRouteToolSlug", () => {
  it("maps public demo tool routes to their catalog slugs", () => {
    expect(managedRouteToolSlug("/calculator")).toBe("calculator");
    expect(managedRouteToolSlug("/tools/calculator")).toBe("calculator");
    expect(managedRouteToolSlug("/password-generator")).toBe("password-generator");
    expect(managedRouteToolSlug("/qr-generator")).toBe("qr-generator");
    expect(managedRouteToolSlug("/weather")).toBe("weather");
    expect(managedRouteToolSlug("/clocks")).toBe("weather");
    expect(managedRouteToolSlug("/shortener")).toBe("url-shortener");
    expect(managedRouteToolSlug("/reviews")).toBe("reviews");
    expect(managedRouteToolSlug("/feedback")).toBe("reviews");
    expect(managedRouteToolSlug("/news")).toBe("news");
    expect(managedRouteToolSlug("/news/sample-article")).toBe("news");
  });

  it("returns null for non-demo, removed, or admin paths", () => {
    expect(managedRouteToolSlug("/")).toBeNull();
    expect(managedRouteToolSlug("/tools")).toBeNull();
    expect(managedRouteToolSlug("/admin")).toBeNull();
    expect(managedRouteToolSlug("/admin/audit-logs")).toBeNull();
    expect(managedRouteToolSlug("/login")).toBeNull();
    expect(managedRouteToolSlug("/recipes")).toBeNull();
    expect(managedRouteToolSlug("/expenses")).toBeNull();
    expect(managedRouteToolSlug("/file-share")).toBeNull();
    expect(managedRouteToolSlug("/data-extract")).toBeNull();
    expect(managedRouteToolSlug("/health-checker")).toBeNull();
    expect(managedRouteToolSlug("/tools/send-email")).toBeNull();
    expect(managedRouteToolSlug("/admin/ai-chat")).toBeNull();
  });
});
