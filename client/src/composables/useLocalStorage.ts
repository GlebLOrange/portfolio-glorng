import { ref, type Ref } from "vue";

import {
  readStorageJson,
  readStorageString,
  writeStorageJson,
  writeStorageString,
} from "@/utils/safeStorage";

function readStorage<T>(key: string, defaultValue: T): T {
  const parsed = readStorageJson("local", key);
  return parsed === undefined ? defaultValue : (parsed as T);
}

function writeStorage<T>(key: string, value: T): void {
  writeStorageJson("local", key, value);
}

/**
 * Reactive localStorage-backed ref with JSON serialization.
 * Callers must validate parsed data before use (see sanitizeGuestWeatherLocations).
 */
export function useLocalStorage<T>(key: string, defaultValue: T): Ref<T> {
  const stored = ref(readStorage(key, defaultValue)) as Ref<T>;

  return new Proxy(stored, {
    get(target, prop, receiver) {
      if (prop === "value") {
        return target.value;
      }
      return Reflect.get(target, prop, receiver);
    },
    set(target, prop, value, receiver) {
      if (prop === "value") {
        target.value = value as T;
        writeStorage(key, value as T);
        return true;
      }
      return Reflect.set(target, prop, value, receiver);
    },
  }) as Ref<T>;
}

/** String localStorage without JSON quotes (for simple text prefs). */
export function useLocalStorageString(
  key: string,
  defaultValue: string,
): { value: Ref<string>; set: (next: string) => void } {
  const value = ref(defaultValue);

  const stored = readStorageString("local", key)?.trim();
  if (stored) {
    value.value = stored;
  }

  function set(next: string): void {
    const trimmed = next.trim();
    if (!trimmed) {
      return;
    }
    value.value = trimmed;
    writeStorageString("local", key, trimmed);
  }

  return { value, set };
}
