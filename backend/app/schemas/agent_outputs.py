"""Validated, agent-facing output contracts used before persistence.

These schemas intentionally mirror Alma's current prompts.  Optional fields
are included only where current prompts do not reliably provide them.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class NutritionIngredientOutput(BaseModel):
    item: str = Field(min_length=1)
    quantity: str = Field(min_length=1)
    calories: int = Field(ge=0)


class NutritionMealOutput(BaseModel):
    name: str = Field(min_length=1)
    quantity: str = Field(min_length=1)
    ingredients: list[NutritionIngredientOutput] = Field(min_length=1)
    calories: int = Field(ge=0)
    steps: list[str] = Field(min_length=1)
    protein: float | None = Field(default=None, ge=0)
    carbohydrates: float | None = Field(default=None, ge=0)
    fat: float | None = Field(default=None, ge=0)
    dietary_notes: str | None = None


class NutritionDayOutput(BaseModel):
    breakfast: list[NutritionMealOutput] = Field(default_factory=list)
    lunch: list[NutritionMealOutput] = Field(default_factory=list)
    dinner: list[NutritionMealOutput] = Field(default_factory=list)
    snacks: list[NutritionMealOutput] = Field(default_factory=list)


class NutritionPlanOutput(BaseModel):
    """Current nutrition-agent output, normalized from top-level ``day_n`` keys."""
    days: dict[str, NutritionDayOutput] = Field(min_length=1)

    @classmethod
    def from_llm(cls, payload: Any) -> "NutritionPlanOutput":
        if not isinstance(payload, dict):
            raise ValueError("Nutrition output must be a JSON object")
        return cls.model_validate({"days": payload})

    @field_validator("days")
    @classmethod
    def validate_day_names(cls, value: dict[str, NutritionDayOutput]):
        if any(not key.startswith("day_") for key in value):
            raise ValueError("Nutrition day keys must use the day_n format")
        return value

    def as_plan_data(self) -> dict[str, dict[str, list[dict[str, Any]]]]:
        return {day: output.model_dump(mode="json") for day, output in self.days.items()}


class ExerciseWorkoutOutput(BaseModel):
    activity: str = Field(min_length=1)
    duration: str | None = None  # Current prompt returns text such as "10 mins".
    duration_minutes: int | None = Field(default=None, ge=0)
    sets: int | None = Field(default=None, ge=0)
    repetitions: int | None = Field(default=None, ge=0)
    calories_burned: int | None = Field(default=None, ge=0)
    notes: str | None = None


class ExercisePlanOutput(BaseModel):
    safety_assessment: str | None = None
    intensity: Literal["very_low", "low", "moderate", "high", "recovery", "rest_only"]
    plan: list[ExerciseWorkoutOutput] = Field(min_length=1)
    warnings: list[str] = Field(default_factory=list)
    recovery_advice: str | None = None
    medical_disclaimer: str | None = None


class MentalHealthSuggestionOutput(BaseModel):
    title: str = Field(min_length=1)
    description: str = Field(min_length=1)


class MentalHealthAnalysisOutput(BaseModel):
    detected_mood: str = Field(min_length=1)
    key_themes: list[str] = Field(default_factory=list)
    mood_score: int | None = Field(default=None, ge=0, le=10)
    stress_level: int | None = Field(default=None, ge=0, le=10)


class MentalHealthResponseOutput(BaseModel):
    acknowledgment: str = Field(min_length=1)
    suggestions: list[MentalHealthSuggestionOutput] = Field(default_factory=list)
    closing_encouragement: str | None = None


class MentalHealthOutput(BaseModel):
    analysis: MentalHealthAnalysisOutput
    response: MentalHealthResponseOutput


class GroceryItemOutput(BaseModel):
    item: str = Field(min_length=1)
    quantity: str | None = None
    unit: str | None = None
    category: str | None = None
    priority: Literal["low", "normal", "high"] = "normal"
    related_meal: str | None = None


class GroceryListOutput(BaseModel):
    items: list[GroceryItemOutput] = Field(min_length=1)


class HealthMetricOutput(BaseModel):
    metric_type: Literal["heart_rate", "spo2", "bp_systolic", "bp_diastolic"]
    value: float = Field(ge=0)
    unit: str = Field(min_length=1)
    recorded_at: datetime
    source: str = "manual"


class PersistenceFailure(Exception):
    """Safe application-level persistence error; callers must not expose DB details."""
