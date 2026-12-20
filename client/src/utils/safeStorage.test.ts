import { afterEach, describe, expect, it, vi } from "vitest";

import {
  readStorageJson,
  readStorageString,
  removeStorageItem,
  writeStorageJson,
  writeStorageString,
} from "@/utils/safeStorage";

describe("safeStorage", () => {
  afterEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    vi.restoreAllMocks();
  });

  it("round-trips strings and JSON in local and session storage", () => {
    writeStorageString("local", "k1", "hello");
    expect(readStorageString("local", "k1")).toBe("hello");
    removeStorageItem("local", "k1");
    expect(readStorageString("local", "k1")).toBeNull();

    writeStorageJson("session", "k2", { a: 1, b: null });
    expect(readStorageJson("session", "k2")).toEqual({ a: 1, b: null });

    writeStorageJson("local", "k3", null);
    expect(readStorageJson("local", "k3")).toBeNull();
    expect(readStorageJson("local", "missing")).toBeUndefined();
  });

  it("returns undefined on corrupt JSON instead of throwing", () => {
    writeStorageString("local", "bad", "{not-json");
    expect(readStorageJson("local", "bad")).toBeUndefined();
  });

  it("swallows SecurityError / quota errors on read, write, and remove", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("full", "QuotaExceededError");
    });
    vi.spyOn(Storage.prototype, "removeItem").mockImplementation(() => {
      throw new DOMException("blocked", "SecurityError");
    });

    expect(readStorageString("local", "k")).toBeNull();
    expect(readStorageJson("session", "k")).toBeUndefined();
    expect(() => writeStorageString("local", "k", "v")).not.toThrow();
    expect(() => writeStorageJson("session", "k", { x: 1 })).not.toThrow();
    expect(() => removeStorageItem("local", "k")).not.toThrow();
  });
});
