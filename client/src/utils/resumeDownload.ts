const PDF_SPEC = {
  path: "/resume/pdf",
  accept: "application/pdf",
  filename: "gleb.y.cv.pdf",
  contentTypeIncludes: "application/pdf",
} as const;

export async function downloadResumeExport(): Promise<void> {
  const spec = PDF_SPEC;
  const { api } = await import("@/composables/useApi");
  const response = await api.get<Blob>(spec.path, {
    responseType: "blob",
    headers: { Accept: spec.accept },
  });
  const contentType = String(
    response.headers["content-type"] ?? response.data.type ?? "",
  ).toLowerCase();
  if (!contentType.includes(spec.contentTypeIncludes)) {
    throw new Error(`CV download did not return ${spec.contentTypeIncludes}`);
  }

  const url = URL.createObjectURL(response.data);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = spec.filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
