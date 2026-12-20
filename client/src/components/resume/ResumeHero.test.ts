import { mount, flushPromises } from "@vue/test-utils";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { defineComponent } from "vue";

import ResumeHero from "@/components/resume/ResumeHero.vue";
import { useResumeCvActions } from "@/composables/useResumeCvActions";
import { RESUME_FALLBACK } from "@/constants/resumeFallback";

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

const ResumeHeroHarness = defineComponent({
  components: { ResumeHero },
  setup() {
    const { isDownloadingCv, showPrintFallback, downloadCv, printPage } = useResumeCvActions();
    return {
      resume: RESUME_FALLBACK,
      isDownloadingCv,
      showPrintFallback,
      downloadCv,
      printPage,
    };
  },
  template: `
    <ResumeHero
      :resume="resume"
      :is-downloading-cv="isDownloadingCv"
      :show-print-fallback="showPrintFallback"
      @download="downloadCv"
      @print="printPage"
    />
  `,
});

describe("ResumeHero", () => {
  beforeEach(() => {
    toast.mockReset();
    downloadResumeExport.mockReset();
    downloadResumeExport.mockResolvedValue(undefined);
  });

  it("renders the resume title headline, explore action, copy email, and download CV", () => {
    const wrapper = mount(ResumeHero, {
      props: { resume: RESUME_FALLBACK },
    });

    expect(wrapper.get("h1").text()).toContain(RESUME_FALLBACK.title);
    expect(wrapper.text()).toContain("explore projects");
    expect(wrapper.text()).toContain("copy email");
    expect(wrapper.text()).toContain("download CV");
    expect(wrapper.text()).not.toContain("Print page instead");
  });

  it("calls downloadResumeExport when download CV is clicked", async () => {
    const wrapper = mount(ResumeHeroHarness);

    const pdfBtn = wrapper
      .findAll("button")
      .find((button) => button.text().includes("download CV"));
    expect(pdfBtn).toBeTruthy();
    await pdfBtn!.trigger("click");
    await flushPromises();

    expect(downloadResumeExport).toHaveBeenCalledTimes(1);
    expect(wrapper.text()).not.toContain("Print page instead");
  });

  it("shows Print page instead after a failed download and prints only when clicked", async () => {
    window.print = window.print ?? (() => {});
    const printSpy = vi.spyOn(window, "print").mockImplementation(() => {});
    downloadResumeExport.mockRejectedValue(new Error("network"));

    const wrapper = mount(ResumeHeroHarness);

    const pdfBtn = wrapper
      .findAll("button")
      .find((button) => button.text().includes("download CV"));
    expect(pdfBtn).toBeTruthy();
    await pdfBtn!.trigger("click");
    await flushPromises();

    expect(printSpy).not.toHaveBeenCalled();
    expect(toast).toHaveBeenCalled();
    expect(wrapper.text()).toContain("PDF unavailable.");
    expect(wrapper.text()).toContain("Print page instead");

    const printBtn = wrapper
      .findAll("button")
      .find((button) => button.text().includes("Print page instead"));
    expect(printBtn).toBeTruthy();
    await printBtn!.trigger("click");
    expect(printSpy).toHaveBeenCalledTimes(1);

    printSpy.mockRestore();
  });
});
