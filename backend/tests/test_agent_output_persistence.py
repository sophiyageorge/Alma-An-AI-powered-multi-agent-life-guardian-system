"""Validation and rollback coverage for the agent-output persistence boundary."""
import json
import os

import pytest
from sqlalchemy.exc import SQLAlchemyError

os.environ["APP_ENV"] = "test"
os.environ["TEST_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from app.database import Base, SessionLocal, engine
import app.models  # noqa: F401
from app.models.user import User
from app.schemas.agent_outputs import PersistenceFailure
from app.services.persistence import (
    save_exercise_plan,
    save_grocery_list,
    save_mood_record,
    save_nutrition_plan,
)


VALID_NUTRITION = {
    "day_1": {
        "breakfast": [{
            "name": "Idli", "quantity": "2 pieces", "calories": 200,
            "ingredients": [{"item": "Rice", "quantity": "100g", "calories": 200}],
            "steps": ["Steam"],
        }],
    }
}


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _user(db):
    user = User(name="Agent", email="agent@example.test", password_hash="hash")
    db.add(user)
    db.commit()
    return user


def test_valid_llm_outputs_persist_normalized_records():
    db = SessionLocal()
    try:
        user = _user(db)
        nutrition = save_nutrition_plan(db, user_id=user.user_id, calories=1800, diet="vegetarian", region="Kerala", goal="maintain", restrictions=[], llm_output=VALID_NUTRITION)
        grocery = save_grocery_list(db, meal_plan_id=nutrition.id, llm_output="2 kg rice\nTomatoes")
        exercise = save_exercise_plan(db, user_id=user.user_id, llm_output={"intensity": "low", "plan": [{"activity": "Walk"}]})
        mood = save_mood_record(db, user_id=user.user_id, journal_text="I am okay", llm_output={"analysis": {"detected_mood": "calm"}, "response": {"acknowledgment": "Glad to hear it."}})

        assert nutrition.meals[0].items[0].details["ingredients"][0]["item"] == "Rice"
        assert grocery.items[0].quantity == "2 kg"
        assert exercise.workouts[0].activity == "Walk"
        assert mood.mood_data["analysis"]["detected_mood"] == "calm"
    finally:
        db.close()


@pytest.mark.parametrize("payload", ["not json", {"day_1": {"breakfast": [{"name": "Incomplete"}]}}])
def test_malformed_or_missing_required_nutrition_output_is_rejected(payload):
    db = SessionLocal()
    try:
        user = _user(db)
        with pytest.raises(PersistenceFailure):
            save_nutrition_plan(db, user_id=user.user_id, calories=1800, diet="vegetarian", region="Kerala", goal="maintain", restrictions=[], llm_output=payload)
    finally:
        db.close()


def test_missing_optional_agent_fields_are_allowed():
    db = SessionLocal()
    try:
        user = _user(db)
        plan = save_exercise_plan(db, user_id=user.user_id, llm_output={"intensity": "recovery", "plan": [{"activity": "Stretching"}]})
        assert plan.workouts[0].duration is None
        assert plan.recovery_advice is None
    finally:
        db.close()


def test_duplicate_plan_is_rejected_without_creating_a_second_record():
    db = SessionLocal()
    try:
        user = _user(db)
        kwargs = dict(user_id=user.user_id, calories=1800, diet="vegetarian", region="Kerala", goal="maintain", restrictions=[], llm_output=VALID_NUTRITION)
        save_nutrition_plan(db, **kwargs)
        with pytest.raises(PersistenceFailure):
            save_nutrition_plan(db, **kwargs)
    finally:
        db.close()


def test_invalid_generation_does_not_overwrite_existing_exercise_plan():
    db = SessionLocal()
    try:
        user = _user(db)
        existing = save_exercise_plan(
            db, user_id=user.user_id,
            llm_output={"intensity": "low", "plan": [{"activity": "Walk"}]},
        )
        with pytest.raises(PersistenceFailure):
            save_exercise_plan(
                db, user_id=user.user_id, existing_plan_id=existing.id,
                llm_output={"intensity": "low", "plan": [{"duration": "10 minutes"}]},
            )
        db.refresh(existing)
        assert existing.intensity == "low"
        assert existing.workouts[0].activity == "Walk"
    finally:
        db.close()


def test_database_failure_rolls_back_safely(monkeypatch):
    db = SessionLocal()
    try:
        user = _user(db)
        rollback_called = False

        def fail_commit():
            raise SQLAlchemyError("simulated database failure")

        original_rollback = db.rollback

        def track_rollback():
            nonlocal rollback_called
            rollback_called = True
            original_rollback()

        monkeypatch.setattr(db, "commit", fail_commit)
        monkeypatch.setattr(db, "rollback", track_rollback)
        with pytest.raises(PersistenceFailure):
            save_mood_record(db, user_id=user.user_id, journal_text="Testing rollback", llm_output={"analysis": {"detected_mood": "calm"}, "response": {"acknowledgment": "Noted."}})
        assert rollback_called
    finally:
        db.close()
