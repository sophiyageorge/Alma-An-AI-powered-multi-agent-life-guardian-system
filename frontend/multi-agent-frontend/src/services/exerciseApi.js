import { apiRequest } from "./http";

export const getExerciseToday = () => apiRequest("/api/exercise/today", { allowNotFound: true });
export const getExerciseHistory = (params = {}) => apiRequest(`/api/exercise/history?${new URLSearchParams(params)}`);
export const getExercisePlan = (planId) => apiRequest(`/api/exercise/plans/${planId}`);
