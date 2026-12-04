const PREFIX = "alma.request-cache";
const memoryCache = new Map();
const inFlight = new Map();

function storageKey(key) {
  const tokenPart = localStorage.getItem("token")?.split(".")[1] || "anonymous";
  return `${PREFIX}:${tokenPart}:${key}`;
}

export function readCached(key) {
  const memory = memoryCache.get(key);
  if (memory) return memory.data;
  try {
    const stored = sessionStorage.getItem(storageKey(key));
    if (!stored) return null;
    const value = JSON.parse(stored);
    if (!value || typeof value !== "object" || !("data" in value)) return null;
    memoryCache.set(key, value);
    return value.data;
  } catch {
    return null;
  }
}

export function cacheResponse(key, data) {
  const value = { data, savedAt: Date.now() };
  memoryCache.set(key, value);
  try { sessionStorage.setItem(storageKey(key), JSON.stringify(value)); } catch { /* cache is optional */ }
}

export function runDeduped(key, request) {
  if (inFlight.has(key)) return inFlight.get(key);
  const pending = Promise.resolve().then(request).finally(() => inFlight.delete(key));
  inFlight.set(key, pending);
  return pending;
}
