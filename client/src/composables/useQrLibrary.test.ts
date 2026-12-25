import { createPinia, setActivePinia } from "pinia";
import { beforeEach, describe, expect, it } from "vitest";

import { useQrLibrary } from "@/composables/useQrLibrary";
import { GUEST_QR_LIBRARY_KEY } from "@/utils/guestQrLibrary";

describe("useQrLibrary guest save across instances", () => {
  beforeEach(() => {
    setActivePinia(createPinia());
    localStorage.clear();
  });

  it("keeps a guest save when another library instance reloads the list", async () => {
    const panel = useQrLibrary();
    const page = useQrLibrary();
    const saved = panel.saveLocal({
      id: null,
      content: "https://example.com",
      label: "demo",
      error_level: "M",
      svg: "<svg></svg>",
    });

    expect(saved.ok).toBe(true);
    await page.loadList();

    expect(page.items.value).toHaveLength(1);
    expect(page.items.value[0]?.content_preview).toBe("https://example.com");
    expect(JSON.parse(localStorage.getItem(GUEST_QR_LIBRARY_KEY) ?? "[]")).toHaveLength(1);
  });
});
