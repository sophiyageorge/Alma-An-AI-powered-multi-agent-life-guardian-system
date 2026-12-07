import { useEffect } from "react";
import { getNutritionWeek } from "../services/nutritionApi";
import { useAsyncData } from "./useAsyncData";

export function useNutrition() {
  const result = useAsyncData(getNutritionWeek, "nutrition-week");

  useEffect(() => {
    if (!result.data || result.data.is_current_week !== false) return undefined;

    const timer = window.setInterval(() => {
      if (document.visibilityState === "visible") void result.reload();
    }, 10_000);

    return () => window.clearInterval(timer);
  }, [result.data?.is_current_week, result.reload]);

  return result;
}
