"""Starter data for a newly registered Alma user.

This is deliberately deterministic and is not presented as an AI-generated
recommendation.  It keeps the first dashboard visit useful while the real
orchestrator has no health history or profile feedback to work with yet.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.services.persistence import (
    save_exercise_plan,
    save_grocery_list,
    save_health_metric,
    save_mood_record,
    save_nutrition_plan,
)
from app.schemas.agent_outputs import HealthMetricOutput


def _meal(name: str, quantity: str, calories: int) -> dict:
    return {
        "name": name,
        "quantity": quantity,
        "calories": calories,
        "ingredients": [{"item": name, "quantity": quantity, "calories": calories}],
        "steps": ["Prepare fresh and serve."],
        "dietary_notes": "Starter example — adjust this plan in your profile.",
    }


def seed_starter_data(db: Session, user_id: int) -> None:
    """Save safe example records so a new account never opens on a blank page."""
    day_template = {
        "breakfast": [_meal("Oats with fruit", "1 bowl", 350)],
        "lunch": [_meal("Vegetable rice bowl", "1 plate", 550)],
        "dinner": [_meal("Lentil soup with roti", "1 bowl", 450)],
        "snacks": [_meal("Mixed nuts", "1 small handful", 180)],
    }
    weekly_plan = {f"day_{day}": day_template for day in range(1, 8)}
    nutrition = save_nutrition_plan(
        db,
        user_id=user_id,
        calories=1800,
        diet="vegetarian",
        region="Unknown",
        goal="maintain weight",
        restrictions=[],
        llm_output=weekly_plan,
    )
    save_grocery_list(
        db,
        meal_plan_id=nutrition.id,
        llm_output={"items": [
            {"item": "Oats", "quantity": "500", "unit": "g", "category": "Grains"},
            {"item": "Seasonal fruit", "quantity": "6", "unit": "pieces", "category": "Produce"},
            {"item": "Lentils", "quantity": "500", "unit": "g", "category": "Pantry"},
            {"item": "Mixed vegetables", "quantity": "1", "unit": "kg", "category": "Produce"},
        ]},
    )
    save_health_metric(db, user_id=user_id, metrics=[
        HealthMetricOutput(metric_type="heart_rate", value=72, unit="bpm", recorded_at=datetime.now(timezone.utc), source="starter_example"),
        HealthMetricOutput(metric_type="spo2", value=98, unit="percent", recorded_at=datetime.now(timezone.utc), source="starter_example"),
    ])
    save_exercise_plan(
        db,
        user_id=user_id,
        llm_output={
            "intensity": "low",
            "plan": [
                {"activity": "Easy walk", "duration": "20 minutes", "notes": "Comfortable pace."},
                {"activity": "Gentle mobility", "duration": "5 minutes", "notes": "Stop if uncomfortable."},
            ],
            "recovery_advice": "This is starter data, not medical advice. Adjust after adding your health information.",
        },
    )
    save_mood_record(
        db,
        user_id=user_id,
        journal_text="Welcome to Alma. This example reflection can be replaced with your own entry.",
        llm_output={
            "analysis": {"detected_mood": "ready", "key_themes": ["getting started"], "mood_score": 7, "stress_level": 3},
            "response": {"acknowledgment": "Welcome — your personal wellness space is ready.", "suggestions": [{"title": "Start small", "description": "Add one health reading or reflection when you are ready."}]},
        },
    )
