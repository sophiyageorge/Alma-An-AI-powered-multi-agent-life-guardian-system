
import { useEffect } from "react";
import Router from "./routes/Router";
import { Toaster } from 'react-hot-toast';
import toast from "react-hot-toast";
import { getNutritionRefreshStatus } from "./services/profileApi";
import { getNutritionWeek } from "./services/nutritionApi";
import { cacheResponse } from "./services/requestCache";




function NutritionRefreshNotifier() {
  useEffect(() => {
    let stopped = false;
    let timer;
    let lastStatus = null;
    let toastId;

    const poll = async () => {
      try {
        const { status } = await getNutritionRefreshStatus();
        if (status === "running" && lastStatus !== "running") {
          toastId = toast.loading("Refreshing your weekly meal plan…");
        } else if (status === "completed" && lastStatus === "running") {
          const refreshedPlan = await getNutritionWeek();
          if (refreshedPlan) cacheResponse("nutrition-week", refreshedPlan);
          toast.success("Your updated meal plan is ready!", { id: toastId, duration: 7000 });
        } else if (status === "failed" && lastStatus === "running") {
          toast.error("Your preferences were saved, but the meal plan could not be refreshed. Your previous plan is still available.", { id: toastId, duration: 8000 });
        }
        lastStatus = status;
      } catch {
        // A temporary polling error should not interrupt navigation or saving.
      }
      if (!stopped) timer = window.setTimeout(poll, 5000);
    };

    void poll();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, []);

  return null;
}

function App() {
 
  return (
   <> 
   <Toaster
  position="top-center"
  reverseOrder={false}
/>
  <NutritionRefreshNotifier />
  <Router />
  </>

    
  );


}

export default App;
