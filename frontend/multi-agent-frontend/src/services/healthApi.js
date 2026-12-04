import { apiRequest, jsonRequest } from "./http";

export const getHealthMetrics = (params = {}) => apiRequest(`/api/health/metrics?${new URLSearchParams(params)}`);
export const getHealthMetricType = (metricType, params = {}) => apiRequest(`/api/health/metrics/${metricType}?${new URLSearchParams(params)}`);

// Health creation remains on Alma's existing write endpoint until its API is versioned.
export const saveHealthMetrics = (payload) => jsonRequest("/health/health-metrics/", { method: "POST", body: JSON.stringify(payload) });
