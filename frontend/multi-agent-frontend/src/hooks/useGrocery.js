import { getCurrentGroceryList } from "../services/groceryApi";
import { useAsyncData } from "./useAsyncData";

export const useGrocery = () => useAsyncData(getCurrentGroceryList, "grocery-current");
