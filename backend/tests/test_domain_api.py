"""Endpoint coverage for normalized, user-scoped domain APIs."""
import os
from datetime import date, datetime, timezone
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
os.environ["TEST_DATABASE_URL"] = "sqlite+pysqlite:///:memory:"

from app.database import Base, SessionLocal, engine, get_db
from app.dependencies import get_current_user
import app.models  # noqa: F401
from app.models.user import User
from app.routers import api_exercise, api_grocery, api_health, api_mental_health, api_nutrition
from app.schemas.agent_outputs import HealthMetricOutput
from app.services.persistence import (
    save_exercise_plan, save_grocery_list, save_health_metric, save_mood_record,
    save_nutrition_plan,
)


VALID_NUTRITION = {
    "day_1": {"breakfast": [{
        "name": "Idli", "quantity": "2 pieces", "calories": 200,
        "ingredients": [{"item": "Rice", "quantity": "100g", "calories": 200}],
        "steps": ["Steam"],
    }]}
}


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def _client_for(user_id: int) -> TestClient:
    app = FastAPI()
    for router in (api_nutrition.router, api_exercise.router, api_health.router, api_mental_health.router, api_grocery.router):
        app.include_router(router)

    def override_db():
        db = SessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(user_id=user_id)
    return TestClient(app)


def test_normalized_domain_endpoints_are_structured_and_user_scoped():
    db = SessionLocal()
    try:
        first = User(name="First", email="api-first@example.test", password_hash="hash")
        second = User(name="Second", email="api-second@example.test", password_hash="hash")
        db.add_all([first, second])
        db.commit()

        today_payload = {f"day_{date.today().weekday() + 1}": VALID_NUTRITION["day_1"]}
        first_plan = save_nutrition_plan(db, user_id=first.user_id, calories=1800, diet="vegetarian", region="Kerala", goal="maintain", restrictions=[], llm_output=today_payload)
        second_plan = save_nutrition_plan(db, user_id=second.user_id, calories=1800, diet="vegetarian", region="Kerala", goal="maintain", restrictions=[], llm_output=today_payload)
        save_grocery_list(db, meal_plan_id=first_plan.id, llm_output="2 kg rice\nTomatoes")
        first_exercise = save_exercise_plan(db, user_id=first.user_id, llm_output={"intensity": "low", "plan": [{"activity": "Walk", "duration": "10 mins"}]})
        second_exercise = save_exercise_plan(db, user_id=second.user_id, llm_output={"intensity": "low", "plan": [{"activity": "Run"}]})
        now = datetime.now(timezone.utc)
        save_health_metric(db, user_id=first.user_id, metrics=[HealthMetricOutput(metric_type="heart_rate", value=72, unit="bpm", recorded_at=now)])
        save_health_metric(db, user_id=second.user_id, metrics=[HealthMetricOutput(metric_type="heart_rate", value=88, unit="bpm", recorded_at=now)])
        save_mood_record(db, user_id=first.user_id, journal_text="I feel calm", llm_output={"analysis": {"detected_mood": "calm"}, "response": {"acknowledgment": "I hear you."}})
    finally:
        db.close()

    client = _client_for(first.user_id)

    nutrition_today = client.get("/api/nutrition/today")
    assert nutrition_today.status_code == 200
    assert nutrition_today.json()["meals"][0]["items"][0]["name"] == "Idli"
    assert "meal_plan_text" not in nutrition_today.json()
    assert client.get("/api/nutrition/history?limit=1").json()["total"] == 1
    assert client.get(f"/api/nutrition/plans/{first_plan.id}").status_code == 200
    assert client.get(f"/api/nutrition/plans/{second_plan.id}").status_code == 404

    assert client.get("/api/exercise/today").status_code == 200
    assert client.get("/api/exercise/history?limit=1").json()["items"][0]["workouts"][0]["activity"] == "Walk"
    assert client.get(f"/api/exercise/plans/{first_exercise.id}").status_code == 200
    assert client.get(f"/api/exercise/plans/{second_exercise.id}").status_code == 404

    snapshots = client.get("/api/health/metrics?limit=10")
    assert snapshots.status_code == 200
    assert snapshots.json()["total"] == 1
    typed_metrics = client.get("/api/health/metrics/heart_rate?limit=10")
    assert typed_metrics.status_code == 200
    assert typed_metrics.json()["items"][0]["value"] == 72

    assert client.get("/api/mental-health/today").json()["mood"] == "calm"
    assert client.get("/api/mental-health/history?limit=1").json()["total"] == 1

    assert client.get("/api/grocery/current").json()["items"][0]["item"] == "rice"
    assert client.get("/api/grocery/history?limit=1").json()["total"] == 1


def test_domain_endpoints_return_safe_not_found_and_validation_statuses():
    db = SessionLocal()
    try:
        user = User(name="Empty", email="api-empty@example.test", password_hash="hash")
        db.add(user)
        db.commit()
    finally:
        db.close()

    client = _client_for(user.user_id)
    assert client.get("/api/nutrition/today").status_code == 404
    assert client.get("/api/exercise/today").status_code == 404
    assert client.get("/api/mental-health/today").status_code == 404
    assert client.get("/api/grocery/current").status_code == 404
    assert client.get("/api/health/metrics/unknown").status_code == 422
