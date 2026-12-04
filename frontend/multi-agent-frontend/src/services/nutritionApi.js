import { apiRequest } from "./http";

export const getNutritionToday = () => apiRequest("/api/nutrition/today", { allowNotFound: true });
export const getNutritionHistory = (params = {}) => apiRequest(`/api/nutrition/history?${new URLSearchParams(params)}`);
export const getNutritionPlan = (planId) => apiRequest(`/api/nutrition/plans/${planId}`);

export const getNutritionWeek = async () => {
  const today = await getNutritionToday();
  if (!today) return null;

  const plan = await getNutritionPlan(today.plan_id);
  return { ...plan, today: today.date };
};
