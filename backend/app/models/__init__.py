"""Import all models so Alembic and SQLAlchemy metadata see every table."""
from app.models.agent_run import AgentRun
from app.models.exercise import ExerciseRecommendation, Workout
from app.models.health import HealthMetrics
from app.models.mental_health import JournalEntry
from app.models.nutrition_response_cache import NutritionResponseCache
from app.models.user import User
from app.models.user_profile import UserProfile
from app.models.weekly_meal_plan import GroceryItem, GroceryList, Meal, MealItem, WeeklyMealPlan

__all__ = [
    "AgentRun", "ExerciseRecommendation", "GroceryItem", "GroceryList", "HealthMetrics",
    "JournalEntry", "Meal", "MealItem", "NutritionResponseCache", "User", "UserProfile", "WeeklyMealPlan", "Workout",
]
