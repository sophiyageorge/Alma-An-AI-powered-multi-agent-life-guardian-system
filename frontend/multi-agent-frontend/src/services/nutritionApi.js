import { apiRequest } from "./http";

export const getNutritionToday = () => apiRequest("/api/nutrition/today", { allowNotFound: true });
export const getNutritionHistory = (params = {}) => apiRequest(`/api/nutrition/history?${new URLSearchParams(params)}`);
export const getNutritionPlan = (planId) => apiRequest(`/api/nutrition/plans/${planId}`);

function localDateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function previousWeekEndDate() {
  const monday = new Date();
  monday.setHours(0, 0, 0, 0);
  monday.setDate(monday.getDate() - ((monday.getDay() + 6) % 7));
  monday.setDate(monday.getDate() - 1);
  return localDateKey(monday);
}

export const getNutritionWeek = async () => {
  const today = await getNutritionToday();
  if (today) {
    const plan = await getNutritionPlan(today.plan_id);
    return { ...plan, today: today.date, is_current_week: true };
  }

  const history = await getNutritionHistory({ limit: 20, end_date: previousWeekEndDate() });
  const previousPlan = history.items?.find((plan) => plan.meals?.length);
  return previousPlan ? { ...previousPlan, today: null, is_current_week: false } : null;
};
