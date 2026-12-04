"""
Health Metrics API Routes
-------------------------

Provides endpoints for managing user health metrics.
These endpoints are used by wearable integrations,
manual user input, and AI health agents.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from sqlalchemy import func
from datetime import datetime, timedelta
from app.orchestrator.state import OrchestratorState
from app.crud.user_profile import get_profile

from app.database import get_db
from app.database import SessionLocal
from app.dependencies import get_current_user
from app.schemas.health import (
    HealthMetricsCreate,
    HealthMetricsUpdate,
    HealthMetricsResponse
)

from app.crud.health import (
    create_health_metric,
    get_health_metric_by_id,
    get_today_health_metrics,
    get_user_health_history,
    update_health_metric,
    delete_health_metric
)
from app.models.user import User
from app.models.health import HealthMetrics

from app.orchestrator.graph import build_graph

from app.core.logging_config import setup_logger

logger = setup_logger(__name__)

router = APIRouter(
    prefix="/health-metrics",
    tags=["Health Metrics"]
)



def run_orchestrator(user_id: int):
    """Build and invoke the wellness graph using the user's saved profile."""
    db = SessionLocal()
    try:
        profile = get_profile(db, user_id)
        if not profile:
            raise HTTPException(status_code=404, detail="User profile not found")

        user_profile = {
            "user_id": user_id,
            "calories": profile.calories,
            "diet": profile.diet,
            "goal": profile.goal,
            "region": profile.region,
            "restrictions": profile.restrictions or [],
            "meal_type": profile.meal_type,
        }
        state: OrchestratorState = {
            "user_profile": user_profile,
            "db": db,
            "health_data": None,
            "journal_text": None,
            "meal_plan_approved": False,
            "exercise_plan_approved": False,
            "anomaly_detected": False,
            "compliance_passed": True,
        }
        logger.info("Invoking orchestrator graph for user_id=%s", user_id)
        graph = build_graph()
        final_state = graph.invoke(state)
        logger.info("Orchestrator completed successfully for user_id=%s", user_id)
        return final_state
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Orchestrator failed", extra={"user_id": user_id})
        raise HTTPException(
            status_code=500,
            detail="Failed to initialize wellness workflow"
        ) from e
    finally:
        db.close()

# ---------------------------------------------------------
# Create Health Metric
# ---------------------------------------------------------

@router.post(
    "/",
    response_model=HealthMetricsResponse,
    summary="Create health metrics entry"
)
def create_metric(
    data: HealthMetricsCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Insert a new health metrics entry.
    """
    user_id = current_user.user_id
    print("inside health post",user_id)
    metric = create_health_metric(db, data,user_id)

    try:
        # A saved reading triggers the complete health → emergency → wellness graph.
        run_orchestrator(user_id)
    except HTTPException:
        # The reading has already been saved; retain the normal create response
        # if downstream AI generation is temporarily unavailable.
        logger.exception("Orchestrator failed after saving health metric | user_id=%s", user_id)

   
    # -----------------------------
    # 4️⃣ Return saved metric
    # -----------------------------
    if not metric:
        raise HTTPException(
            status_code=404,
            detail="No health metrics found for today"
        )
    return metric


# ---------------------------------------------------------
# Get Health Metric By ID
# ---------------------------------------------------------

@router.get(
    "/{metric_id}",
    response_model=HealthMetricsResponse,
    summary="Get health metric by ID"
)
def get_metric(
    metric_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve a single health metric entry.
    """

    metric = get_health_metric_by_id(db, metric_id)

    if not metric:
        raise HTTPException(
            status_code=404,
            detail="Health metric not found"
        )
    if metric.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health metric not found")

    return metric


# ---------------------------------------------------------
# Get Today's Health Metrics
# ---------------------------------------------------------

@router.get(
    "/user/{user_id}/today",
    response_model=HealthMetricsResponse,
    summary="Get today's health metrics"
)
def get_today_metrics(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve today's health metrics for a user.
    Used by the Health Agent.
    """

    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health metrics not found")
    metrics = get_today_health_metrics(db, user_id)

    if metrics is None:
        raise HTTPException(
            status_code=404,
            detail="No health metrics found for today"
        )

    return metrics


# ---------------------------------------------------------
# Get User Health History
# ---------------------------------------------------------

@router.get(
    "/user/{user_id}/history",
    response_model=List[HealthMetricsResponse],
    summary="Get health history"
)
def get_health_history(
    user_id: int,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieve historical health metrics for a user.
    """

    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health history not found")
    history = get_user_health_history(db, user_id, limit)

    return history


# ---------------------------------------------------------
# Update Health Metric
# ---------------------------------------------------------

@router.put(
    "/{metric_id}",
    response_model=HealthMetricsResponse,
    summary="Update health metric"
)
def update_metric(
    metric_id: int,
    data: HealthMetricsUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Update an existing health metric entry.
    """

    existing = get_health_metric_by_id(db, metric_id)
    if not existing or existing.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health metric not found")
    metric = update_health_metric(db, metric_id, data)

    if not metric:
        raise HTTPException(
            status_code=404,
            detail="Health metric not found"
        )

    return metric


# ---------------------------------------------------------
# Delete Health Metric
# ---------------------------------------------------------

@router.delete(
    "/{metric_id}",
    summary="Delete health metric"
)
def delete_metric(
    metric_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Delete a health metric entry.
    """

    existing = get_health_metric_by_id(db, metric_id)
    if not existing or existing.user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health metric not found")
    success = delete_health_metric(db, metric_id)

    if not success:
        raise HTTPException(
            status_code=404,
            detail="Health metric not found"
        )

    return {"message": "Health metric deleted successfully"}


#     from fastapi import APIRouter, Depends
# from sqlalchemy.orm import Session
# from app.database import get_db

# from sqlalchemy import func

# router = APIRouter()

@router.get("/health/last-week")
def get_last_week_health(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns health metrics for the last 7 days.
    """
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health history not found")
    start_date = datetime.utcnow() - timedelta(days=7)

    # Current date
    today = datetime.utcnow()

    # Find start of current week (Monday)
    start_of_current_week = today - timedelta(days=today.weekday())

    # Start of previous week (7 days before start of current week)
    start_of_prev_week = start_of_current_week - timedelta(days=7)

    # End of previous week (1 day before start of current week)
    end_of_prev_week = start_of_current_week - timedelta(seconds=1)

    rows = db.query(HealthMetrics).filter(
    HealthMetrics.user_id == user_id,
    HealthMetrics.timestamp >= start_of_prev_week,
    HealthMetrics.timestamp <= end_of_prev_week
).order_by(HealthMetrics.timestamp.asc()).all()
    result = [
        {
            "timestamp": row.timestamp.isoformat(),
            "heart_rate": row.heart_rate,
            "spo2": row.spo2,
            "bp_systolic": row.bp_systolic,
            "bp_diastolic": row.bp_diastolic
        }
        for row in rows
    ]

    return result

@router.get("/health/last-month")
def get_last_month_health(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns health metrics for the last 30 days.
    """
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Health history not found")
    start_date = datetime.utcnow() - timedelta(days=30)

    rows = db.query(HealthMetrics).filter(
        HealthMetrics.user_id == user_id,
        HealthMetrics.timestamp >= start_date
    ).order_by(HealthMetrics.timestamp.asc()).all()

    result = [
        {
            "timestamp": row.timestamp.isoformat(),
            "heart_rate": row.heart_rate,
            "spo2": row.spo2,
            "bp_systolic": row.bp_systolic,
            "bp_diastolic": row.bp_diastolic
        }
        for row in rows
    ]

    return result
