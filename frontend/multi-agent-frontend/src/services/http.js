import { apiUrl } from "../api/baseUrl";

const REQUEST_TIMEOUT_MS = 60_000;

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

function authHeaders() {
  const token = localStorage.getItem("token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

export async function apiRequest(path, options = {}) {
  const {
    allowNotFound = false,
    redirectOnUnauthorized = true,
    timeoutMs = REQUEST_TIMEOUT_MS,
    ...fetchOptions
  } = options;
  const controller = new AbortController();
  const timeoutId = window.setTimeout(() => controller.abort(), timeoutMs);
  let response;
  try {
    response = await fetch(apiUrl(path), {
      ...fetchOptions,
      signal: controller.signal,
      headers: { ...authHeaders(), ...fetchOptions.headers },
    });
  } catch (error) {
    if (error.name === "AbortError") throw new ApiError("The request timed out. Please retry.");
    throw new ApiError("Unable to reach Alma. Check your connection and retry.");
  } finally {
    window.clearTimeout(timeoutId);
  }

  if (response.status === 401 && redirectOnUnauthorized) {
    localStorage.removeItem("token");
    window.location.assign("/");
    throw new ApiError("Your session has expired.", 401);
  }

  if (allowNotFound && response.status === 404) return null;
  const raw = await response.text();
  let payload = null;
  if (raw) {
    try {
      payload = JSON.parse(raw);
    } catch {
      throw new ApiError("Alma returned an invalid response. Please retry.", response.status);
    }
  }
  if (!response.ok) {
    throw new ApiError(payload?.detail || "Unable to complete this request.", response.status);
  }
  if (payload === null) throw new ApiError("Alma returned an empty response. Please retry.", response.status);
  return payload;
}

export function jsonRequest(path, options = {}) {
  return apiRequest(path, {
    ...options,
    headers: { "Content-Type": "application/json", ...options.headers },
  });
}

export function getCurrentUserId() {
  const token = localStorage.getItem("token");
  if (!token) return null;
  try {
    const payload = token.split(".")[1]?.replace(/-/g, "+").replace(/_/g, "/");
    if (!payload) return null;
    const decoded = JSON.parse(atob(payload.padEnd(payload.length + ((4 - (payload.length % 4)) % 4), "=")));
    const userId = Number(decoded.sub);
    return Number.isFinite(userId) ? userId : null;
  } catch {
    return null;
  }
}
