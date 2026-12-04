"""Pure ORM-to-response transformations for normalized domain APIs."""
from datetime import date

from app.models.exercise import ExerciseRecommendation
from app.models.health import HealthMetrics
from app.models.mental_health import JournalEntry
from app.models.weekly_meal_plan import GroceryList, Meal, WeeklyMealPlan
from app.schemas.api_responses import (
    ExercisePlanResponse, GroceryItemResponse, GroceryListResponse, HealthSnapshotResponse,
    MealItemResponse, MealResponse, MentalHealthResponse, NutritionPlanResponse, WorkoutResponse,
)


def meal_response(meal: Meal) -> MealResponse:
    return MealResponse(
        id=meal.id, meal_date=meal.meal_date, meal_type=meal.meal_type,
        items=[MealItemResponse(id=item.id, name=item.name, calories=item.calories, details=item.details or {}) for item in meal.items],
    )


def nutrition_response(plan: WeeklyMealPlan) -> NutritionPlanResponse:
    return NutritionPlanResponse(
        id=plan.id, week_start=plan.week_start, daily_calorie_target=plan.calories,
        diet=plan.diet, region=plan.region, goal=plan.goal, restrictions=plan.restrictions or [],
        approved=plan.is_approved, meals=[meal_response(meal) for meal in plan.meals],
        created_at=plan.created_at, updated_at=plan.updated_at,
    )


def exercise_response(plan: ExerciseRecommendation) -> ExercisePlanResponse:
    recommendation = plan.recommendation or {}
    return ExercisePlanResponse(
        id=plan.id, health_metric_id=plan.health_metric_id, intensity=plan.intensity,
        safety_assessment=recommendation.get("safety_assessment"), warnings=recommendation.get("warnings", []),
        recovery_advice=plan.recovery_advice,
        workouts=[WorkoutResponse(id=workout.id, activity=workout.activity, duration=workout.duration, notes=workout.notes, sequence=workout.sequence) for workout in sorted(plan.workouts, key=lambda item: item.sequence)],
        created_at=plan.created_at, updated_at=plan.updated_at,
    )


def health_response(metric: HealthMetrics) -> HealthSnapshotResponse:
    return HealthSnapshotResponse(
        id=metric.id, recorded_at=metric.timestamp, source=metric.source,
        heart_rate=metric.heart_rate, spo2=metric.spo2,
        bp_systolic=metric.bp_systolic, bp_diastolic=metric.bp_diastolic,
    )


def mental_health_response(entry: JournalEntry) -> MentalHealthResponse:
    mood_data = entry.mood_data or {}
    analysis = mood_data.get("analysis", {})
    response = mood_data.get("response", {})
    return MentalHealthResponse(
        id=entry.id, journal_text=entry.journal_text, language=entry.language, duration=entry.duration,
        mood=analysis.get("detected_mood"), mood_score=analysis.get("mood_score"),
        stress_level=analysis.get("stress_level"), themes=analysis.get("key_themes", []),
        acknowledgment=response.get("acknowledgment"), suggestions=response.get("suggestions", []),
        closing_encouragement=response.get("closing_encouragement"),
        recorded_at=entry.date_created, updated_at=entry.updated_at,
    )


def grocery_response(grocery_list: GroceryList) -> GroceryListResponse:
    return GroceryListResponse(
        id=grocery_list.id, nutrition_plan_id=grocery_list.nutrition_plan_id,
        shop_number=grocery_list.shop_number, is_current=grocery_list.is_current,
        items=[GroceryItemResponse(id=item.id, item=item.name, quantity=item.quantity, category=item.category, checked=item.is_checked) for item in grocery_list.items],
        created_at=grocery_list.created_at, updated_at=grocery_list.updated_at,
    )
