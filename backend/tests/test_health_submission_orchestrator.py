"""Health submission should persist a reading, then invoke the LangGraph flow."""
import os
from types import SimpleNamespace

os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("TEST_DATABASE_URL", "sqlite+pysqlite:///:memory:")

from app.orchestrator import graph as orchestrator_graph
from app.routers import health as health_router
from app.schemas.health import HealthMetricsCreate


def test_health_submission_runs_full_orchestrator_after_saving(monkeypatch):
    events = []

    class FakeSession:
        def close(self):
            events.append("db_closed")

    fake_session = FakeSession()
    monkeypatch.setattr(health_router, "SessionLocal", lambda: fake_session)
    monkeypatch.setattr(
        health_router,
        "get_profile",
        lambda db, user_id: SimpleNamespace(
            calories=1800,
            diet="vegetarian",
            goal="maintain weight",
            region="Unknown",
            restrictions=[],
            meal_type="home food",
        ),
    )

    saved_metric = SimpleNamespace(id=17, heart_rate=75)

    def save_metric(db, data, user_id):
        events.append("metric_saved")
        return saved_metric

    monkeypatch.setattr(health_router, "create_health_metric", save_metric)

    def health_node(state):
        assert "metric_saved" in events
        events.append("health")
        state["health_data"] = {"alert_level": "normal"}
        state["emergency_triggered"] = False
        return state

    def record_node(name):
        def node(state):
            events.append(name)
            return state
        return node

    monkeypatch.setattr(orchestrator_graph, "health_agent", health_node)
    monkeypatch.setattr(orchestrator_graph, "emergency_alert_agent", record_node("emergency"))
    monkeypatch.setattr(orchestrator_graph, "nutrition_agent", record_node("nutrition"))
    monkeypatch.setattr(orchestrator_graph, "exercise_agent", record_node("exercise"))
    monkeypatch.setattr(orchestrator_graph, "mental_health_agent", record_node("mental"))

    result = health_router.create_metric(
        data=HealthMetricsCreate(heart_rate=75),
        db=object(),
        current_user=SimpleNamespace(user_id=42),
    )

    assert result is saved_metric
    assert events[:6] == [
        "metric_saved",
        "health",
        "emergency",
        "nutrition",
        "exercise",
        "mental",
    ]
    assert events[-1] == "db_closed"
