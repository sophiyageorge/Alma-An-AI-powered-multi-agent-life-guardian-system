import { getHealthMetrics } from "../services/healthApi";
import { useAsyncData } from "./useAsyncData";

export const useHealth = (params = { limit: 30 }) =>
  useAsyncData(() => getHealthMetrics(params), `health-${JSON.stringify(params)}`);
