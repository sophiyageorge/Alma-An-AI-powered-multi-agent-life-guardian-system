from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.domain import HealthRepository
from app.routers.api_serializers import health_response
from app.schemas.api_responses import HealthMetricValueResponse, HealthSnapshotResponse, Page

router = APIRouter(prefix="/api/health", tags=["API Health"])
_UNITS = {"heart_rate": "bpm", "spo2": "percent", "bp_systolic": "mmHg", "bp_diastolic": "mmHg"}


@router.get("/metrics", response_model=Page[HealthSnapshotResponse])
def get_metrics(offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), start_at: datetime | None = None, end_at: datetime | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    metrics, total = HealthRepository.history(db, current_user.user_id, offset, limit, start_at, end_at)
    return Page(items=[health_response(metric) for metric in metrics], offset=offset, limit=limit, total=total)


@router.get("/metrics/{metric_type}", response_model=Page[HealthMetricValueResponse])
def get_metric_type(metric_type: Literal["heart_rate", "spo2", "bp_systolic", "bp_diastolic"], offset: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=100), start_at: datetime | None = None, end_at: datetime | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    metrics, total = HealthRepository.metric_history(db, current_user.user_id, metric_type, offset, limit, start_at, end_at)
    values = [HealthMetricValueResponse(metric_type=metric_type, value=getattr(metric, metric_type), unit=_UNITS[metric_type], recorded_at=metric.timestamp, source=metric.source) for metric in metrics]
    return Page(items=values, offset=offset, limit=limit, total=total)
