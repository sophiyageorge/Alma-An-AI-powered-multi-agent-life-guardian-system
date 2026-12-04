import { apiRequest, getCurrentUserId, jsonRequest } from "./http";

export function getProfile() {
  const userId = getCurrentUserId();
  if (!userId) return Promise.reject(new Error("Your session does not contain a user ID."));
  return apiRequest(`/profile/${userId}`);
}

export function updateProfile(profile) {
  const userId = getCurrentUserId();
  if (!userId) return Promise.reject(new Error("Your session does not contain a user ID."));
  return jsonRequest(`/profile/${userId}`, {
    method: "PUT",
    body: JSON.stringify(profile),
    timeoutMs: 120_000,
  });
}

export function getNutritionRefreshStatus() {
  const userId = getCurrentUserId();
  if (!userId) return Promise.reject(new Error("Your session does not contain a user ID."));
  return apiRequest(`/profile/${userId}/nutrition-refresh-status`);
}

export function requestNutritionRefresh() {
  const userId = getCurrentUserId();
  if (!userId) return Promise.reject(new Error("Your session does not contain a user ID."));
  return jsonRequest(`/profile/${userId}/nutrition-refresh`, { method: "POST", body: "{}" });
}
