import type { ResumeData } from "@/types";

const PAREN_RE = /\([^)]*\)/g;
const NON_ALNUM_RE = /[^a-z0-9]+/g;

export function skillId(label: string): string {
  const cleaned = label.toLowerCase().replace(PAREN_RE, "");
  return cleaned.replace(NON_ALNUM_RE, "-").replace(/^-+|-+$/g, "");
}

export type ShareProfileSelection = {
  sections?: string[];
  skills?: string[];
  projects?: string[];
};

/** Deterministic `/profile` path+query (sorted values, fixed param order). */
export function buildShareProfilePath(selection: ShareProfileSelection = {}): string {
  const parts: string[] = [];
  for (const key of ["sections", "skills", "projects"] as const) {
    const values = selection[key] ?? [];
    const cleaned = [...new Set(values.map((value) => value.trim()).filter(Boolean))].sort();
    if (cleaned.length > 0) {
      parts.push(`${key}=${cleaned.join(",")}`);
    }
  }
  return parts.length > 0 ? `/profile?${parts.join("&")}` : "/profile";
}

export function parseShareCsv(raw: unknown): string[] {
  if (typeof raw !== "string" || !raw.trim()) return [];
  return raw
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean);
}

export function hasShareFilters(selection: ShareProfileSelection): boolean {
  return Boolean(
    selection.sections?.length || selection.skills?.length || selection.projects?.length,
  );
}

/** Drop ignored ids so the cut line only names what the API applied. */
export function appliedShareSelection(
  selection: ShareProfileSelection,
  ignored: {
    ignored_skills?: string[];
    ignored_projects?: string[];
    ignored_sections?: string[];
  },
): ShareProfileSelection {
  const skipSkills = new Set(ignored.ignored_skills ?? []);
  const skipProjects = new Set(ignored.ignored_projects ?? []);
  const skipSections = new Set(ignored.ignored_sections ?? []);
  return {
    sections: (selection.sections ?? []).filter((id) => !skipSections.has(id)),
    skills: (selection.skills ?? []).filter((id) => !skipSkills.has(id)),
    projects: (selection.projects ?? []).filter((id) => !skipProjects.has(id)),
  };
}

export function formatShareCutNote(selection: ShareProfileSelection): string {
  const parts: string[] = [];
  if (selection.sections?.length) {
    parts.push(`sections: ${selection.sections.join(", ")}`);
  }
  if (selection.skills?.length) {
    parts.push(`skills: ${selection.skills.join(", ")}`);
  }
  if (selection.projects?.length) {
    parts.push(`projects: ${selection.projects.join(", ")}`);
  }
  return parts.join(" · ");
}

/** Match server `profile_seo_title` for tab/OG consistency. */
export function profileSeoTitle(data: ResumeData): string {
  const skillLabels = data.skills.flatMap((group) => group.items).slice(0, 4);
  if (skillLabels.length > 0) {
    return `${data.name} — ${skillLabels.join(", ")}`;
  }
  const projectNames = data.projects.slice(0, 2).map((project) => project.name);
  if (projectNames.length > 0) {
    return `${data.name} — ${projectNames.join(", ")}`;
  }
  return `${data.name} — ${data.title}`;
}
