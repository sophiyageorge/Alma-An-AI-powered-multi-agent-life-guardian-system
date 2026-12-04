"""Structured exercise persistence; no raw LLM response column is retained."""
from __future__ import annotations

import json

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.types import JSON

from app.database import Base


class ExerciseRecommendation(Base):
    __tablename__ = "exercise_plans"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    health_metric_id = Column(Integer, ForeignKey("health_metrics.id", ondelete="SET NULL"), nullable=True, index=True)
    intensity = Column(String(50), nullable=True)
    recommendation = Column(JSON, nullable=False, default=dict)
    recovery_advice = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    workouts = relationship("Workout", back_populates="exercise_plan", cascade="all, delete-orphan")

    @property
    def llm_response(self) -> str:
        """Legacy API projection built from validated structured recommendation data."""
        return json.dumps(self.recommendation or {})

    @property
    def plan(self) -> str:
        return json.dumps((self.recommendation or {}).get("plan", []))

    @plan.setter
    def plan(self, value: str) -> None:
        data = dict(self.recommendation or {})
        data["plan"] = json.loads(value) if isinstance(value, str) else value
        self.recommendation = data

    @property
    def warnings(self) -> str:
        return json.dumps((self.recommendation or {}).get("warnings", []))

    @warnings.setter
    def warnings(self, value: str) -> None:
        data = dict(self.recommendation or {})
        data["warnings"] = json.loads(value) if isinstance(value, str) else value
        self.recommendation = data


class Workout(Base):
    __tablename__ = "workouts"

    id = Column(Integer, primary_key=True)
    exercise_plan_id = Column(Integer, ForeignKey("exercise_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    activity = Column(String(255), nullable=False)
    duration = Column(String(100), nullable=True)
    notes = Column(Text, nullable=True)
    sequence = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    exercise_plan = relationship("ExerciseRecommendation", back_populates="workouts")
