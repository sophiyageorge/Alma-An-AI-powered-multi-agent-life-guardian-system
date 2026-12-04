import { getExerciseToday } from "../services/exerciseApi";
import { useAsyncData } from "./useAsyncData";

export const useExercise = () => useAsyncData(getExerciseToday, "exercise-today");
