import { apiRequest } from "./http";

export const getCurrentGroceryList = () => apiRequest("/api/grocery/current", { allowNotFound: true });
export const getGroceryHistory = (params = {}) => apiRequest(`/api/grocery/history?${new URLSearchParams(params)}`);
