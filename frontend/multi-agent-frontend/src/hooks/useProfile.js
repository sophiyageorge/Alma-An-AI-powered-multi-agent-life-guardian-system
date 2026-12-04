import { getProfile } from "../services/profileApi";
import { useAsyncData } from "./useAsyncData";

export const useProfile = () => useAsyncData(getProfile, "profile");
