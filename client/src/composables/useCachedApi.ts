import { ref, toValue, type MaybeRefOrGetter, type Ref } from "vue";

interface CacheEntry {
  data: unknown;
  ts: number;
  expiresAt: number;
}

const cache = new Map<string, CacheEntry>();
const inflight = new Map<string, Promise<unknown>>();
const DEFAULT_TTL_MS = 5 * 60 * 1000;
const MAX_CACHE_ENTRIES = 64;
let cacheGeneration = 0;

function pruneCache(): void {
  const now = Date.now();
  for (const [key, entry] of cache) {
    if (now >= entry.expiresAt) {
      cache.delete(key);
    }
  }
  if (cache.size <= MAX_CACHE_ENTRIES) {
    return;
  }
  const sorted = [...cache.entries()].sort((a, b) => a[1].ts - b[1].ts);
  const excess = cache.size - MAX_CACHE_ENTRIES;
  for (let i = 0; i < excess; i += 1) {
    cache.delete(sorted[i][0]);
  }
}

async function fetchAndCache<T>(url: string, ttlMs: number): Promise<T> {
  const existing = inflight.get(url);
  if (existing) {
    return existing as Promise<T>;
  }

  const startGen = cacheGeneration;
  // ponytail: defer axios until a fetch runs so clearCachedApi stays shell-safe
  const request = import("@/composables/useApi")
    .then(({ api }) => api.get<T>(url))
    .then((res) => {
      if (startGen === cacheGeneration) {
        const now = Date.now();
        const prior = cache.get(url);
        const expiresAt = prior ? Math.min(prior.expiresAt, now + ttlMs) : now + ttlMs;
        cache.set(url, { data: res.data, ts: now, expiresAt });
        pruneCache();
      }
      return res.data;
    })
    .finally(() => {
      if (inflight.get(url) === request) {
        inflight.delete(url);
      }
    });

  inflight.set(url, request);
  return request;
}

/**
 * Returns cached API data if still fresh, otherwise fetches and caches.
 * Concurrent fetches for the same URL share one in-flight promise.
 * TTL defaults to 5 minutes.
 */
export function useCachedApi<T>(
  url: MaybeRefOrGetter<string>,
  ttlMs: number = DEFAULT_TTL_MS,
): { data: Ref<T | null>; loading: Ref<boolean>; fetch: () => Promise<void> } {
  const data = ref<T | null>(null) as Ref<T | null>;
  const loading = ref(true);
  let generation = 0;

  async function load(): Promise<void> {
    const resolved = toValue(url);
    const requestGen = ++generation;
    const startCacheGen = cacheGeneration;

    const cached = cache.get(resolved);
    if (cached && Date.now() < cached.expiresAt) {
      if (requestGen === generation && startCacheGen === cacheGeneration) {
        data.value = cached.data as T;
        loading.value = false;
      }
      return;
    }
    if (cached) {
      cache.delete(resolved);
    }

    loading.value = true;
    try {
      const payload = await fetchAndCache<T>(resolved, ttlMs);
      if (requestGen !== generation || startCacheGen !== cacheGeneration) {
        return;
      }
      data.value = payload;
    } catch (err) {
      if (requestGen !== generation || startCacheGen !== cacheGeneration) {
        return;
      }
      if (import.meta.env.DEV) console.error(`[useCachedApi] ${resolved}`, err);
      throw err;
    } finally {
      if (requestGen === generation && startCacheGen === cacheGeneration) {
        loading.value = false;
      }
    }
  }

  return { data, loading, fetch: load };
}

/** Clear all cached API responses (e.g. on logout or session expiry). */
export function clearCachedApi(): void {
  cacheGeneration += 1;
  cache.clear();
  inflight.clear();
}
