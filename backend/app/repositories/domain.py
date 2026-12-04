"""Read repositories for normalized APIs. Routers never issue ORM queries directly."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.exercise import ExerciseRecommendation, Workout
from app.models.health import HealthMetrics
from app.models.mental_health import JournalEntry
from app.models.weekly_meal_plan import GroceryItem, GroceryList, Meal, MealItem, WeeklyMealPlan


def _page(db: Session, statement, count_statement, offset: int, limit: int):
    total = db.scalar(count_statement) or 0
    rows = db.scalars(statement.offset(offset).limit(limit)).unique().all()
    return rows, total


class NutritionRepository:
    _options = (selectinload(WeeklyMealPlan.meals).selectinload(Meal.items),)

    @classmethod
    def get(cls, db: Session, user_id: int, plan_id: int):
        return db.scalars(select(WeeklyMealPlan).where(WeeklyMealPlan.id == plan_id, WeeklyMealPlan.user_id == user_id).options(*cls._options)).unique().first()

    @classmethod
    def today(cls, db: Session, user_id: int, current_date: date):
        week_start = current_date.fromordinal(current_date.toordinal() - current_date.weekday())
        return db.scalars(select(WeeklyMealPlan).where(WeeklyMealPlan.user_id == user_id, WeeklyMealPlan.week_start == week_start).options(*cls._options)).unique().first()

    @classmethod
    def history(cls, db: Session, user_id: int, offset: int, limit: int, start_date: date | None, end_date: date | None):
        conditions = [WeeklyMealPlan.user_id == user_id]
        if start_date:
            conditions.append(WeeklyMealPlan.week_start >= start_date)
        if end_date:
            conditions.append(WeeklyMealPlan.week_start <= end_date)
        return _page(db, select(WeeklyMealPlan).where(*conditions).options(*cls._options).order_by(WeeklyMealPlan.week_start.desc()), select(func.count()).select_from(WeeklyMealPlan).where(*conditions), offset, limit)


class ExerciseRepository:
    _options = (selectinload(ExerciseRecommendation.workouts),)

    @classmethod
    def get(cls, db: Session, user_id: int, plan_id: int):
        return db.scalars(select(ExerciseRecommendation).where(ExerciseRecommendation.id == plan_id, ExerciseRecommendation.user_id == user_id).options(*cls._options)).unique().first()

    @classmethod
    def today(cls, db: Session, user_id: int, start: datetime, end: datetime):
        return db.scalars(select(ExerciseRecommendation).where(ExerciseRecommendation.user_id == user_id, ExerciseRecommendation.created_at >= start, ExerciseRecommendation.created_at < end).options(*cls._options).order_by(ExerciseRecommendation.created_at.desc())).unique().first()

    @classmethod
    def history(cls, db: Session, user_id: int, offset: int, limit: int, start: datetime | None, end: datetime | None):
        conditions = [ExerciseRecommendation.user_id == user_id]
        if start:
            conditions.append(ExerciseRecommendation.created_at >= start)
        if end:
            conditions.append(ExerciseRecommendation.created_at < end)
        return _page(db, select(ExerciseRecommendation).where(*conditions).options(*cls._options).order_by(ExerciseRecommendation.created_at.desc()), select(func.count()).select_from(ExerciseRecommendation).where(*conditions), offset, limit)


class HealthRepository:
    @classmethod
    def history(cls, db: Session, user_id: int, offset: int, limit: int, start: datetime | None, end: datetime | None):
        conditions = [HealthMetrics.user_id == user_id]
        if start:
            conditions.append(HealthMetrics.timestamp >= start)
        if end:
            conditions.append(HealthMetrics.timestamp < end)
        return _page(db, select(HealthMetrics).where(*conditions).order_by(HealthMetrics.timestamp.desc()), select(func.count()).select_from(HealthMetrics).where(*conditions), offset, limit)

    @classmethod
    def metric_history(cls, db: Session, user_id: int, metric_type: str, offset: int, limit: int, start: datetime | None, end: datetime | None):
        column = getattr(HealthMetrics, metric_type)
        conditions = [HealthMetrics.user_id == user_id, column.is_not(None)]
        if start:
            conditions.append(HealthMetrics.timestamp >= start)
        if end:
            conditions.append(HealthMetrics.timestamp < end)
        return _page(db, select(HealthMetrics).where(*conditions).order_by(HealthMetrics.timestamp.desc()), select(func.count()).select_from(HealthMetrics).where(*conditions), offset, limit)


class MentalHealthRepository:
    @classmethod
    def today(cls, db: Session, user_id: int, start: datetime, end: datetime):
        return db.scalars(select(JournalEntry).where(JournalEntry.user_id == user_id, JournalEntry.date_created >= start, JournalEntry.date_created < end).order_by(JournalEntry.date_created.desc())).first()

    @classmethod
    def history(cls, db: Session, user_id: int, offset: int, limit: int, start: datetime | None, end: datetime | None):
        conditions = [JournalEntry.user_id == user_id]
        if start:
            conditions.append(JournalEntry.date_created >= start)
        if end:
            conditions.append(JournalEntry.date_created < end)
        return _page(db, select(JournalEntry).where(*conditions).order_by(JournalEntry.date_created.desc()), select(func.count()).select_from(JournalEntry).where(*conditions), offset, limit)


class GroceryRepository:
    _options = (selectinload(GroceryList.items),)

    @classmethod
    def current(cls, db: Session, user_id: int):
        return db.scalars(select(GroceryList).where(GroceryList.user_id == user_id, GroceryList.is_current.is_(True)).options(*cls._options).order_by(GroceryList.updated_at.desc())).unique().first()

    @classmethod
    def history(cls, db: Session, user_id: int, offset: int, limit: int, start: datetime | None, end: datetime | None):
        conditions = [GroceryList.user_id == user_id]
        if start:
            conditions.append(GroceryList.created_at >= start)
        if end:
            conditions.append(GroceryList.created_at < end)
        return _page(db, select(GroceryList).where(*conditions).options(*cls._options).order_by(GroceryList.created_at.desc()), select(func.count()).select_from(GroceryList).where(*conditions), offset, limit)
