import { ref } from "vue";

import { useNotify } from "@/composables/useNotify";
import { captureClientError } from "@/instrument";
import { getApiErrorMessageFromBlob } from "@/types/api";
import { downloadResumeExport } from "@/utils/resumeDownload";

/** Shared chrome + page CV actions so header Download CV and hero print fallback stay in sync. */
const inquiryOpen = ref(false);
const isDownloadingCv = ref(false);
const showPrintFallback = ref(false);

/** Shared actions & fallback telemetry for PortfolioPage, ProfilePage, and site chrome. */
export function useResumeCvActions() {
  const { toast } = useNotify();

  async function downloadCv(): Promise<void> {
    if (isDownloadingCv.value) return;
    isDownloadingCv.value = true;
    showPrintFallback.value = false;
    try {
      await downloadResumeExport();
    } catch (err) {
      captureClientError(err, { info: "resume.download_pdf" });
      toast(await getApiErrorMessageFromBlob(err, "Failed to download CV"), "error");
      showPrintFallback.value = true;
    } finally {
      isDownloadingCv.value = false;
    }
  }

  function printPage(): void {
    window.print();
  }

  function openInquiry(): void {
    inquiryOpen.value = true;
  }

  function closeInquiry(): void {
    inquiryOpen.value = false;
  }

  return {
    inquiryOpen,
    isDownloadingCv,
    showPrintFallback,
    downloadCv,
    printPage,
    openInquiry,
    closeInquiry,
  };
}
