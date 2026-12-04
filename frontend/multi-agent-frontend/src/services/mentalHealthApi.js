import { apiRequest, jsonRequest } from "./http";

export const getMentalHealthToday = () => apiRequest("/api/mental-health/today", { allowNotFound: true });
export const getMentalHealthHistory = (params = {}) => apiRequest(`/api/mental-health/history?${new URLSearchParams(params)}`);
export const submitTextJournal = (journalText, mood) => jsonRequest("/api/mental-health/journal", {
  method: "POST",
  body: JSON.stringify({ journal_text: journalText, mood }),
  timeoutMs: 120_000,
});

export async function transcribeJournal(audioBlob) {
  const formData = new FormData();
  formData.append("file", audioBlob, "recording.mp4");
  return apiRequest("/stt/transcribe", { method: "POST", body: formData, timeoutMs: 180_000 });
}
