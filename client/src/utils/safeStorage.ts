export type StorageArea = "local" | "session";

function getStorage(area: StorageArea): Storage | null {
  try {
    if (area === "local") {
      return typeof localStorage === "undefined" ? null : localStorage;
    }
    return typeof sessionStorage === "undefined" ? null : sessionStorage;
  } catch {
    return null;
  }
}

/** Read a raw string value from Web Storage; returns null when missing or blocked. */
export function readStorageString(area: StorageArea, key: string): string | null {
  const storage = getStorage(area);
  if (!storage) return null;
  try {
    return storage.getItem(key);
  } catch {
    return null;
  }
}

/** Write a raw string value to Web Storage, ignoring quota or privacy-mode errors. */
export function writeStorageString(area: StorageArea, key: string, value: string): void {
  const storage = getStorage(area);
  if (!storage) return;
  try {
    storage.setItem(key, value);
  } catch {
    // ignore quota / private mode / blocked storage
  }
}

/** Remove an item from Web Storage, ignoring blocked-storage errors. */
export function removeStorageItem(area: StorageArea, key: string): void {
  const storage = getStorage(area);
  if (!storage) return;
  try {
    storage.removeItem(key);
  } catch {
    // ignore blocked storage
  }
}

/** Read and JSON-parse a value from Web Storage; returns undefined when missing, invalid, or blocked. */
export function readStorageJson(area: StorageArea, key: string): unknown {
  const raw = readStorageString(area, key);
  if (raw === null) return undefined;
  try {
    return JSON.parse(raw) as unknown;
  } catch {
    return undefined;
  }
}

/** JSON-serialize and write a value to Web Storage, ignoring serialization/quota/privacy errors. */
export function writeStorageJson(area: StorageArea, key: string, value: unknown): void {
  try {
    writeStorageString(area, key, JSON.stringify(value));
  } catch {
    // ignore unserializable value
  }
}
