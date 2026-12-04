import { getMentalHealthToday } from "../services/mentalHealthApi";
import { useAsyncData } from "./useAsyncData";

export const useMentalHealth = () => useAsyncData(getMentalHealthToday, "mental-health-today");
