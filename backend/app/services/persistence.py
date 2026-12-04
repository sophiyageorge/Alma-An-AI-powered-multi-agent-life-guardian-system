"""Validated normalization and transactional persistence for agent outputs."""
from __future__ import annotations

import json
import logging
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any

from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.exercise import ExerciseRecommendation, Workout
from app.models.health import HealthMetrics
from app.models.mental_health import JournalEntry
from app.models.weekly_meal_plan import GroceryItem, GroceryList, Meal, MealItem, WeeklyMealPlan
from app.schemas.agent_outputs import (
    ExercisePlanOutput,
    GroceryItemOutput,
    GroceryListOutput,
    HealthMetricOutput,
    MentalHealthOutput,
    NutritionPlanOutput,
    PersistenceFailure,
)

logger = logging.getLogger(__name__)


def _commit(db: Session, entity):
    try:
        db.add(entity)
        db.commit()
        db.refresh(entity)
        return entity
    except (IntegrityError, SQLAlchemyError) as exc:
        db.rollback()
        raise PersistenceFailure("Unable to save validated application data") from exc


def _coerce_json(payload: Any, label: str) -> Any:
    if isinstance(payload, str):
        try:
            return json.loads(payload)
        except json.JSONDecodeError as exc:
            raise PersistenceFailure(f"Malformed {label} output") from exc
    return payload


def save_nutrition_plan(
    db: Session,
    *,
    user_id: int,
    calories: int | None,
    diet: str | None,
    region: str | None,
    goal: str | None,
    restrictions: list[str] | None,
    llm_output: Any,
    week_start: date | None = None,
) -> WeeklyMealPlan:
    """Validate a nutrition response and persist normalized plans, meals and items."""
    try:
        output = NutritionPlanOutput.from_llm(_coerce_json(llm_output, "nutrition"))
    except (ValidationError, ValueError) as exc:
        logger.warning("Rejected invalid nutrition LLM output error_type=%s", type(exc).__name__)
        raise PersistenceFailure("Invalid nutrition output") from exc

    week_start = week_start or (datetime.now(timezone.utc).date() - timedelta(days=datetime.now(timezone.utc).weekday()))
    if db.query(WeeklyMealPlan.id).filter_by(user_id=user_id, week_start=week_start).first():
        raise PersistenceFailure("A nutrition plan already exists for this user and week")

    plan = WeeklyMealPlan(
        user_id=user_id,
        week_start=week_start,
        calories=calories,
        diet=diet,
        region=region,
        goal=goal,
        restrictions=restrictions or [],
        plan_data=output.as_plan_data(),
    )
    for fallback_offset, (day_key, day) in enumerate(output.days.items()):
        try:
            day_offset = max(0, int(day_key.removeprefix("day_")) - 1)
        except ValueError:
            day_offset = fallback_offset
        for meal_type, entries in day.model_dump().items():
            if not entries:
                continue
            meal = Meal(user_id=user_id, meal_date=week_start + timedelta(days=day_offset), meal_type=meal_type)
            for entry in entries:
                ingredients = entry.pop("ingredients")
                meal.items.append(MealItem(
                    name=entry["name"],
                    calories=entry["calories"],
                    details={**entry, "ingredients": ingredients},
                ))
            plan.meals.append(meal)
    return _commit(db, plan)


def save_exercise_plan(
    db: Session,
    *,
    user_id: int,
    llm_output: Any,
    health_metric_id: int | None = None,
    existing_plan_id: int | None = None,
) -> ExerciseRecommendation:
    """Persist a validated exercise plan and its individual workouts atomically."""
    try:
        output = ExercisePlanOutput.model_validate(_coerce_json(llm_output, "exercise"))
    except (ValidationError, ValueError) as exc:
        logger.warning("Rejected invalid exercise LLM output error_type=%s", type(exc).__name__)
        raise PersistenceFailure("Invalid exercise output") from exc

    plan = db.get(ExerciseRecommendation, existing_plan_id) if existing_plan_id else None
    if plan is not None and plan.user_id != user_id:
        raise PersistenceFailure("Exercise plan does not belong to user")
    if plan is None:
        plan = ExerciseRecommendation(user_id=user_id)

    structured = output.model_dump(mode="json")
    plan.health_metric_id = health_metric_id
    plan.intensity = output.intensity
    plan.recommendation = structured
    plan.recovery_advice = output.recovery_advice
    plan.workouts = [
        Workout(
            user_id=user_id,
            activity=item.activity,
            duration=item.duration or (f"{item.duration_minutes} minutes" if item.duration_minutes is not None else None),
            notes=item.notes,
            sequence=index,
        )
        for index, item in enumerate(output.plan)
    ]
    return _commit(db, plan)


def save_health_metric(db: Session, *, user_id: int, metrics: list[HealthMetricOutput]) -> HealthMetrics:
    """Map validated metric events into Alma's existing health snapshot model."""
    if not metrics:
        raise PersistenceFailure("At least one health metric is required")
    recorded_at = max(metric.recorded_at for metric in metrics)
    snapshot = HealthMetrics(user_id=user_id, timestamp=recorded_at, source=metrics[0].source)
    for metric in metrics:
        setattr(snapshot, metric.metric_type, int(metric.value))
    return _commit(db, snapshot)


def save_mood_record(
    db: Session,
    *,
    user_id: int,
    journal_text: str,
    llm_output: Any,
    language: str = "en",
    duration: float | None = None,
    journal_id: int | None = None,
) -> JournalEntry:
    """Validate mood analysis and save it separately from the user's journal text."""
    if not journal_text or not journal_text.strip():
        raise PersistenceFailure("Journal text is required")
    try:
        output = MentalHealthOutput.model_validate(_coerce_json(llm_output, "mental health"))
    except (ValidationError, ValueError) as exc:
        logger.warning("Rejected invalid mental-health LLM output error_type=%s", type(exc).__name__)
        raise PersistenceFailure("Invalid mental health output") from exc

    entry = db.get(JournalEntry, journal_id) if journal_id else None
    if entry is not None and entry.user_id != user_id:
        raise PersistenceFailure("Journal entry does not belong to user")
    if entry is None:
        entry = JournalEntry(user_id=user_id)
    entry.journal_text = journal_text
    entry.language = language
    entry.duration = duration
    entry.mood_data = output.model_dump(mode="json")
    # Assign explicitly as well as retaining the database default. This keeps
    # records readable on legacy databases whose column was added after the
    # table was first created and therefore has no server-side default.
    entry.updated_at = datetime.now(timezone.utc)
    return _commit(db, entry)


def normalize_grocery_output(llm_output: Any) -> GroceryListOutput:
    """Accept Alma's current line-list response, or a future structured JSON list."""
    payload = _coerce_json(llm_output, "grocery") if not isinstance(llm_output, str) or llm_output.lstrip().startswith(("{", "[")) else llm_output
    try:
        if isinstance(payload, dict):
            return GroceryListOutput.model_validate(payload)
        if isinstance(payload, list):
            return GroceryListOutput.model_validate({"items": payload})
        lines = [line.strip("-• ").strip() for line in str(payload).splitlines() if line.strip()]
        return GroceryListOutput(items=[_grocery_item_from_line(line) for line in lines])
    except (ValidationError, ValueError) as exc:
        logger.warning("Rejected invalid grocery LLM output error_type=%s", type(exc).__name__)
        raise PersistenceFailure("Invalid grocery output") from exc


def _grocery_item_from_line(line: str) -> GroceryItemOutput:
    match = re.match(r"^(?P<quantity>\d+(?:\.\d+)?)\s*(?P<unit>kg|g|ml|l|pcs?|pieces?|cups?)?\s+(?P<item>.+)$", line, re.I)
    if match:
        return GroceryItemOutput(item=match.group("item"), quantity=match.group("quantity"), unit=match.group("unit"))
    return GroceryItemOutput(item=line)


def save_grocery_list(
    db: Session,
    *,
    meal_plan_id: int,
    llm_output: Any,
    shop_number: str | None = None,
) -> GroceryList:
    """Validate and persist a grocery list as individual queryable items."""
    output = normalize_grocery_output(llm_output)
    plan = db.get(WeeklyMealPlan, meal_plan_id)
    if plan is None:
        raise PersistenceFailure("Nutrition plan not found")
    grocery_list = next((item for item in plan.grocery_lists if item.is_current), None)
    if grocery_list is None:
        grocery_list = GroceryList(nutrition_plan=plan, user_id=plan.user_id, is_current=True)
    grocery_list.shop_number = shop_number or grocery_list.shop_number
    grocery_list.items = [
        GroceryItem(
            name=item.item,
            quantity=" ".join(part for part in [item.quantity, item.unit] if part) or None,
            category=item.category,
        )
        for item in output.items
    ]
    return _commit(db, grocery_list)
