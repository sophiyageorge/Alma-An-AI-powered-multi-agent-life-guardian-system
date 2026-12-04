import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import AppLayout from "../components/layout/AppLayout";
import LandingPage from "../LandingPage";
import ProtectedRouter from "../ProtectedRouter";

const DashboardPage = lazy(() => import("../pages/Dashboard/DashboardPage"));
const NutritionPage = lazy(() => import("../pages/Nutrition/NutritionPage"));
const ExercisePage = lazy(() => import("../pages/Exercise/ExercisePage"));
const HealthPage = lazy(() => import("../pages/Health/HealthPage"));
const MentalHealthPage = lazy(() => import("../pages/MentalHealth/MentalHealthPage"));
const GroceryPage = lazy(() => import("../pages/Grocery/GroceryPage"));
const ProfilePage = lazy(() => import("../pages/Profile/ProfilePage"));

const loadingPage = <div className="min-h-screen bg-slate-950 p-8 text-center text-gray-300">Loading page…</div>;

export default function Router() {
  return (
    <BrowserRouter>
      <Suspense fallback={loadingPage}>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route element={<ProtectedRouter />}>
            <Route element={<AppLayout />}>
              <Route path="/home" element={<DashboardPage />} />
              <Route path="/nutrition" element={<NutritionPage />} />
              <Route path="/exercise" element={<ExercisePage />} />
              <Route path="/health" element={<HealthPage />} />
              <Route path="/mental-health" element={<MentalHealthPage />} />
              <Route path="/grocery" element={<GroceryPage />} />
              <Route path="/profile" element={<ProfilePage />} />
            </Route>
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
 
