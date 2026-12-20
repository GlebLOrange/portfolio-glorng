export const SUPERUSER_PERMISSION = "platform:superuser";

export function permissionKey(slug: string, capability: string): string {
  return `${slug}:${capability}`;
}

const CAPABILITY_LABELS: Record<string, string> = {
  read: "view",
  write: "edit",
  admin: "admin",
};

/** Plain-language label for a raw permission token (e.g. platform:superuser). */
export function formatPermissionLabel(
  permission: string,
  serviceNameBySlug?: ReadonlyMap<string, string> | Record<string, string>,
): string {
  if (permission === SUPERUSER_PERMISSION) {
    return "Superuser";
  }
  const sep = permission.indexOf(":");
  if (sep <= 0) {
    return permission;
  }
  const slug = permission.slice(0, sep);
  const capability = permission.slice(sep + 1);
  let serviceName: string | undefined;
  if (serviceNameBySlug instanceof Map) {
    serviceName = serviceNameBySlug.get(slug);
  } else if (serviceNameBySlug) {
    serviceName = (serviceNameBySlug as Record<string, string>)[slug];
  }
  const name = serviceName ?? slug.replace(/-/g, " ");
  const cap = CAPABILITY_LABELS[capability] ?? capability;
  return `${name} · ${cap}`;
}
