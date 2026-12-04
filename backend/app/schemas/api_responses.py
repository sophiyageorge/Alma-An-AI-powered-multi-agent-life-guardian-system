"""Stable response contracts for the versioned, normalized domain APIs."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)
    total: int = Field(ge=0)


class MealItemResponse(BaseModel):
    id: int
    name: str
    calories: int | None
    details: dict[str, Any]


class MealResponse(BaseModel):
    id: int
    meal_date: date
    meal_type: str
    items: list[MealItemResponse]


class NutritionPlanResponse(BaseModel):
    id: int
    week_start: date
    daily_calorie_target: int | None
    diet: str | None
    region: str | None
    goal: str | None
    restrictions: list[str]
    approved: bool
    meals: list[MealResponse]
    created_at: datetime
    updated_at: datetime


class NutritionTodayResponse(BaseModel):
    date: date
    plan_id: int
    daily_calorie_target: int | None
    meals: list[MealResponse]


class WorkoutResponse(BaseModel):
    id: int
    activity: str
    duration: str | None
    notes: str | None
    sequence: int


class ExercisePlanResponse(BaseModel):
    id: int
    health_metric_id: int | None
    intensity: str | None
    safety_assessment: str | None
    warnings: list[str]
    recovery_advice: str | None
    workouts: list[WorkoutResponse]
    created_at: datetime
    updated_at: datetime


class HealthSnapshotResponse(BaseModel):
    id: int
    recorded_at: datetime
    source: str
    heart_rate: int | None
    spo2: int | None
    bp_systolic: int | None
    bp_diastolic: int | None


class HealthMetricValueResponse(BaseModel):
    metric_type: str
    value: int
    unit: str
    recorded_at: datetime
    source: str


class MentalHealthResponse(BaseModel):
    id: int
    journal_text: str
    language: str
    duration: float | None
    mood: str | None
    mood_score: int | None
    stress_level: int | None
    themes: list[str]
    acknowledgment: str | None
    suggestions: list[dict[str, str]]
    closing_encouragement: str | None = None
    recorded_at: datetime
    updated_at: datetime


class GroceryItemResponse(BaseModel):
    id: int
    item: str
    quantity: str | None
    category: str | None
    checked: bool


class GroceryListResponse(BaseModel):
    id: int
    nutrition_plan_id: int
    shop_number: str | None
    is_current: bool
    items: list[GroceryItemResponse]
    created_at: datetime
    updated_at: datetime
