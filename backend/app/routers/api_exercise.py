from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.domain import ExerciseRepository
from app.routers.api_serializers import exercise_response
from app.schemas.api_responses import ExercisePlanResponse, Page

router = APIRouter(prefix="/api/exercise", tags=["API Exercise"])


def _today_bounds():
    start = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    return start, start + timedelta(days=1)


@router.get("/today", response_model=ExercisePlanResponse)
def get_today(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start, end = _today_bounds()
    plan = ExerciseRepository.today(db, current_user.user_id, start, end)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No exercise plan for today")
    return exercise_response(plan)


@router.get("/history", response_model=Page[ExercisePlanResponse])
def get_history(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), start_at: datetime | None = None, end_at: datetime | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plans, total = ExerciseRepository.history(db, current_user.user_id, offset, limit, start_at, end_at)
    return Page(items=[exercise_response(plan) for plan in plans], offset=offset, limit=limit, total=total)


@router.get("/plans/{plan_id}", response_model=ExercisePlanResponse)
def get_plan(plan_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = ExerciseRepository.get(db, current_user.user_id, plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Exercise plan not found")
    return exercise_response(plan)
