import { getNutritionWeek } from "../services/nutritionApi";
import { useAsyncData } from "./useAsyncData";

export const useNutrition = () => useAsyncData(getNutritionWeek, "nutrition-week");
