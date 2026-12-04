from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.domain import NutritionRepository
from app.routers.api_serializers import meal_response, nutrition_response
from app.schemas.api_responses import NutritionPlanResponse, NutritionTodayResponse, Page

router = APIRouter(prefix="/api/nutrition", tags=["API Nutrition"])


@router.get("/today", response_model=NutritionTodayResponse)
def get_today(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    today = date.today()
    plan = NutritionRepository.today(db, current_user.user_id, today)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No nutrition plan for today")
    return NutritionTodayResponse(date=today, plan_id=plan.id, daily_calorie_target=plan.calories, meals=[meal_response(meal) for meal in plan.meals if meal.meal_date == today])


@router.get("/history", response_model=Page[NutritionPlanResponse])
def get_history(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), start_date: date | None = None, end_date: date | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plans, total = NutritionRepository.history(db, current_user.user_id, offset, limit, start_date, end_date)
    return Page(items=[nutrition_response(plan) for plan in plans], offset=offset, limit=limit, total=total)


@router.get("/plans/{plan_id}", response_model=NutritionPlanResponse)
def get_plan(plan_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    plan = NutritionRepository.get(db, current_user.user_id, plan_id)
    if not plan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nutrition plan not found")
    return nutrition_response(plan)
