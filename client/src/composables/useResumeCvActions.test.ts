import { beforeEach, describe, expect, it, vi } from "vitest";

import { useResumeCvActions } from "@/composables/useResumeCvActions";

const toast = vi.fn();
const downloadResumeExport = vi.fn();

vi.mock("@/composables/useNotify", () => ({
  useNotify: () => ({ toast }),
}));

vi.mock("@/utils/resumeDownload", async () => {
  const actual =
    await vi.importActual<typeof import("@/utils/resumeDownload")>("@/utils/resumeDownload");
  return {
    ...actual,
    downloadResumeExport: (...args: unknown[]) => downloadResumeExport(...args),
  };
});

describe("useResumeCvActions", () => {
  beforeEach(() => {
    toast.mockReset();
    downloadResumeExport.mockReset();
    downloadResumeExport.mockResolvedValue(undefined);
  });

  it("calls downloadResumeExport when downloadCv runs", async () => {
    const { downloadCv, isDownloadingCv, showPrintFallback } = useResumeCvActions();

    await downloadCv();

    expect(downloadResumeExport).toHaveBeenCalledTimes(1);
    expect(isDownloadingCv.value).toBe(false);
    expect(showPrintFallback.value).toBe(false);
  });

  it("shows print fallback after a failed download without auto-printing", async () => {
    window.print = window.print ?? (() => {});
    const printSpy = vi.spyOn(window, "print").mockImplementation(() => {});
    downloadResumeExport.mockRejectedValue(new Error("network"));

    const { downloadCv, printPage, showPrintFallback } = useResumeCvActions();

    await downloadCv();

    expect(printSpy).not.toHaveBeenCalled();
    expect(toast).toHaveBeenCalled();
    expect(showPrintFallback.value).toBe(true);

    printPage();
    expect(printSpy).toHaveBeenCalledTimes(1);

    printSpy.mockRestore();
  });
});
