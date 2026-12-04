import { apiUrl } from "./baseUrl";


// User related endpoints
// export const USER_API = {
//   LOGIN: `${BASE_URL}/auth/login`,
//   REGISTER: `${BASE_URL}/auth/register`,
//   PROFILE: `${BASE_URL}/user/profile`,
// };


export const AUTH_API = {
  LOGIN: apiUrl("/users/login"),
  REGISTER: apiUrl("/users/register"),
};

// Product related endpoints
export const API_ENDPOINTS = {
  GET_MEAL_PLAN: apiUrl("/nutrition/meals"),
  UPDATE_MEAL_PLAN: (userId) => apiUrl(`/profile/${userId}`),
};


export const MEAL_APPROVAL_API = {
  APPROVE_MEAL_PLAN: (mealPlanId, shopNumber) =>
    apiUrl(`/meal-approval/meal-plan/${mealPlanId}/approve?shop_number=${encodeURIComponent(shopNumber)}`),
};

export const EXERCISE_API = {
  GET_RECOMMENDATIONS: apiUrl("/exercise/recommendation"),
};

export const JOURNAL_API = {
    GET_JOURNAL: apiUrl("/stt/journal/today"),
    TRANSCRIBE_AUDIO: apiUrl("/stt/transcribe"),
};

export const PROFILE_API = {
  UPDATE_MEAL_PLAN: (userId) => apiUrl(`/profile/${userId}`),
  GET_USER_PROFILE:(userId)=>apiUrl(`/profile/${userId}`)
};


export const HEALTH_API = {
  CREATE_HEALTH_DATA: apiUrl("/health/health-metrics/"),
  GET_TODAY_HEALTH_METRICS: (userId) =>
    apiUrl(`/health/health-metrics/user/${userId}/today`),
  GET_LAST_WEEK_HEALTH: (userId) =>
    apiUrl(`/health/health-metrics/health/last-week?user_id=${userId}`),
  GET_LAST_MONTH_HEALTH: (userId) =>
    apiUrl(`/health/health-metrics/health/last-month?user_id=${userId}`),
  GET_HEALTH: (userId) => apiUrl(`/health/health-metrics/user/${userId}/today`),
};

