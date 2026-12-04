"""Persistence tests use an isolated test-only database URL."""
import json
import os

os.environ["APP_ENV"] = "test"
os.environ["TEST_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from app.database import Base, SessionLocal, engine
import app.models  # noqa: F401
from app.crud.exercise import save_exercise_entry
from app.crud.health import create_health_metric, get_user_health_history
from app.crud.mental_health import save_journal
from app.crud.weekly_meal_plan import create_weekly_meal_plan
from app.models.agent_run import AgentRun
from app.models.exercise import Workout
from app.models.user import User
from app.schemas.health import HealthMetricsCreate


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def test_structured_persistence_and_user_isolation():
    db = SessionLocal()
    try:
        first = User(name="First", email="first@example.test", password_hash="hash")
        second = User(name="Second", email="second@example.test", password_hash="hash")
        db.add_all([first, second])
        db.commit()

        create_health_metric(db, HealthMetricsCreate(heart_rate=72, spo2=98), first.user_id)
        create_health_metric(db, HealthMetricsCreate(heart_rate=88, spo2=97), second.user_id)
        assert len(get_user_health_history(db, first.user_id)) == 1
        assert get_user_health_history(db, first.user_id)[0].user_id == first.user_id

        plan = create_weekly_meal_plan(
            db, first.user_id, 1800, "vegetarian", "Kerala", "maintain", [],
            json.dumps({"day_1": {"breakfast": [{
                "name": "Oats", "quantity": "1 bowl", "calories": 320,
                "ingredients": [{"item": "Oats", "quantity": "50g", "calories": 320}],
                "steps": ["Cook oats"],
            }]}}),
        )
        assert plan.plan_data["day_1"]["breakfast"][0]["name"] == "Oats"
        assert len(plan.meals) == 1
        assert plan.meals[0].items[0].name == "Oats"

        exercise = save_exercise_entry(
            db, first.user_id, "ignored raw response",
            {"intensity": "low", "plan": [{"activity": "Walk", "duration": "10 min"}], "warnings": []},
        )
        assert json.loads(exercise.llm_response)["plan"][0]["activity"] == "Walk"
        assert db.query(Workout).filter_by(exercise_plan_id=exercise.id).one().activity == "Walk"

        journal = save_journal(db, first.user_id, "I feel calm", json.dumps({
            "analysis": {"detected_mood": "calm"},
            "response": {"acknowledgment": "I hear you."},
        }))
        assert journal.mood_data["analysis"]["detected_mood"] == "calm"
        assert "I feel calm" not in journal.llm_response

        db.add(AgentRun(user_id=first.user_id, agent_name="nutrition", status="completed"))
        db.commit()
        assert db.query(AgentRun).filter_by(user_id=second.user_id).count() == 0
    finally:
        db.close()
