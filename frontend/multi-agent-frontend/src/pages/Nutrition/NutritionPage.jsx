import { useEffect, useMemo, useState } from "react";
import PageState from "../../components/common/PageState";
import SectionTitle from "../../components/common/SectionTitle";
import MealModal from "../../components/dashboard/MealModal";
import { useNutrition } from "../../hooks/useNutrition";

function localDateKey(date) {
  const year = date.getFullYear();
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${year}-${month}-${day}`;
}

function dateFromKey(dateKey) {
  return new Date(`${dateKey}T00:00:00`);
}

export default function NutritionPage() {
  const { data, loading, error, isRefreshing, reload } = useNutrition();
  const [selectedMeal, setSelectedMeal] = useState(null);
  const [selectedDate, setSelectedDate] = useState(localDateKey(new Date()));

  const days = useMemo(() => {
    if (!data?.week_start) return [];
    const start = dateFromKey(data.week_start);
    return Array.from({ length: 7 }, (_, index) => {
      const day = new Date(start);
      day.setDate(start.getDate() + index);
      return { key: localDateKey(day), date: day };
    });
  }, [data?.week_start]);

  const mealDates = useMemo(
    () => new Set(data?.meals?.map((meal) => meal.meal_date) ?? []),
    [data?.meals],
  );
  const fallbackDay = days.find((day) => day.date.getDay() === new Date().getDay() && mealDates.has(day.key));
  const firstDayWithMeals = days.find((day) => mealDates.has(day.key));
  const preferredDate = data?.is_current_week === false
    ? fallbackDay?.key ?? firstDayWithMeals?.key ?? days[0]?.key
    : days.find((day) => day.key === data?.today)?.key
      ?? days.find((day) => day.key === localDateKey(new Date()))?.key
      ?? firstDayWithMeals?.key
      ?? days[0]?.key;
  const visibleSelectedDate = days.some((day) => day.key === selectedDate) ? selectedDate : preferredDate;

  useEffect(() => {
    if (days.some((day) => day.key === selectedDate)) return;
    if (preferredDate) setSelectedDate(preferredDate);
  }, [days, preferredDate, selectedDate]);

  const selectedDay = days.find((day) => day.key === visibleSelectedDate);
  const selectedMeals = data?.meals?.filter((meal) => meal.meal_date === visibleSelectedDate) ?? [];

  return (
    <>
      <SectionTitle
        title="Weekly meal plan"
        description={data?.is_current_week === false
          ? "This week's plan is still being prepared. Showing your latest saved plan for now."
          : "Choose a day to view its meals. Today is selected by default."}
      />
      <PageState loading={loading} error={error} hasData={Boolean(data?.meals?.length)} isRefreshing={isRefreshing} onRetry={reload} empty={!data?.meals?.length} emptyTitle="No nutrition plan saved yet" emptyDescription="Alma has no confirmed meals for this week. This is a placeholder state, not a meal plan.">
        {data?.is_current_week === false && <div className="mb-5 rounded-xl border border-cyan-300/20 bg-cyan-400/5 p-4 text-sm text-cyan-100" role="status">
          Showing the most recent saved meal plan from the week of {dateFromKey(data.week_start).toLocaleDateString(undefined, { month: "long", day: "numeric" })}. This page will switch to the current week's plan when it becomes available.
        </div>}
        <div className="mb-6 rounded-2xl border border-amber-500/20 bg-gradient-to-r from-amber-500/10 to-orange-500/10 p-5">
          <span className="text-sm text-amber-200">Daily target · {selectedDay?.date.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric" }) ?? "Selected day"}</span>
          <p className="text-3xl font-bold text-white">{data?.daily_calorie_target ?? "--"} <span className="text-base font-normal">kcal</span></p>
        </div>
        <div className="mb-6 grid grid-cols-2 gap-2 sm:grid-cols-4 lg:grid-cols-7" role="group" aria-label="Choose a day in the meal plan">
          {days.map(({ key, date }) => {
            const isToday = data?.is_current_week !== false && key === (data?.today ?? localDateKey(new Date()));
            const isSelected = key === selectedDate;
            return (
              <button
                key={key}
                type="button"
                aria-pressed={isSelected}
                onClick={() => setSelectedDate(key)}
                className={`rounded-xl border px-3 py-3 text-left transition ${isSelected ? "border-cyan-300 bg-cyan-300/15 text-white" : "border-white/10 bg-white/5 text-slate-300 hover:border-white/25 hover:bg-white/10"}`}
              >
                <span className="block text-xs font-medium uppercase tracking-wide">{date.toLocaleDateString(undefined, { weekday: "short" })}{isToday ? " · Today" : ""}</span>
                <span className="mt-1 block text-sm font-semibold">{date.toLocaleDateString(undefined, { month: "short", day: "numeric" })}</span>
              </button>
            );
          })}
        </div>
        {selectedMeals.length ? <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {selectedMeals.map((meal) => (
            <section key={meal.id} className="rounded-2xl border border-white/10 bg-white/5 p-5">
              <h3 className="capitalize text-lg font-semibold text-white">{meal.meal_type}</h3>
              <div className="mt-3 space-y-3">
                {meal.items.map((item) => (
                  <button key={item.id} onClick={() => setSelectedMeal({ name: item.name, calories: item.calories, ...item.details })} className="group relative block w-full rounded-xl bg-black/15 p-4 text-left transition hover:bg-white/10 focus:bg-white/10">
                    <span className="font-medium text-white">{item.name}</span>
                    <span className="float-right text-amber-300">{item.calories ?? "--"} kcal</span>
                    <span className="mt-2 block text-xs text-cyan-200">Hover for ingredients & steps · Click for details</span>
                    <span className="pointer-events-none absolute inset-x-2 top-full z-20 mt-2 hidden rounded-xl border border-cyan-300/30 bg-slate-950 p-4 text-left shadow-2xl group-hover:block group-focus:block">
                      <span className="block text-sm font-semibold text-cyan-200">Ingredients</span>
                      <span className="mt-1 block text-xs leading-5 text-slate-200">{item.details?.ingredients?.length ? item.details.ingredients.map((ingredient) => `${ingredient.item} — ${ingredient.quantity}`).join(", ") : "Ingredient details will appear when available."}</span>
                      <span className="mt-3 block text-sm font-semibold text-violet-200">Preparation</span>
                      <span className="mt-1 block text-xs leading-5 text-slate-200">{item.details?.steps?.length ? item.details.steps.map((step, index) => `${index + 1}. ${step}`).join(" ") : "Preparation steps will appear when available."}</span>
                    </span>
                  </button>
                ))}
              </div>
            </section>
          ))}
        </div> : <div className="rounded-2xl border border-white/10 bg-white/5 p-6 text-sm text-slate-300" role="status">No meals are saved for {selectedDay?.date.toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" }) ?? "this day"}.</div>}
      </PageState>
      <MealModal selectedMeal={selectedMeal} onClose={() => setSelectedMeal(null)} />
    </>
  );
}
