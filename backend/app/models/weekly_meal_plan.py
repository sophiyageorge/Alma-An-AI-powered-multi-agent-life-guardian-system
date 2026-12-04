"""Normalized nutrition persistence with legacy-compatible plan attributes."""
from __future__ import annotations

import json

from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.types import JSON

from app.database import Base


class WeeklyMealPlan(Base):
    __tablename__ = "nutrition_plans"
    __table_args__ = (UniqueConstraint("user_id", "week_start", name="uq_nutrition_plans_user_week"),)

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    week_start = Column(Date, nullable=False, index=True)
    calories = Column(Integer, nullable=True)
    diet = Column(String(50), nullable=True)
    region = Column(String(50), nullable=True)
    goal = Column(String(50), nullable=True)
    restrictions = Column(JSON, nullable=False, default=list)
    plan_data = Column(JSON, nullable=False, default=dict)
    is_approved = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    meals = relationship("Meal", back_populates="nutrition_plan", cascade="all, delete-orphan", order_by="Meal.meal_date")
    grocery_lists = relationship("GroceryList", back_populates="nutrition_plan", cascade="all, delete-orphan")

    @property
    def meal_plan_text(self) -> str:
        """Compatibility projection; structured ``plan_data`` is authoritative."""
        return json.dumps(self.plan_data or {})

    @meal_plan_text.setter
    def meal_plan_text(self, value: str) -> None:
        try:
            self.plan_data = json.loads(value) if isinstance(value, str) else value
        except (TypeError, ValueError):
            self.plan_data = {}

    @property
    def shop_number(self):
        current = next((item for item in self.grocery_lists if item.is_current), None)
        return current.shop_number if current else None

    @shop_number.setter
    def shop_number(self, value):
        self._current_grocery_list().shop_number = value

    @property
    def grocery_list(self):
        current = next((item for item in self.grocery_lists if item.is_current), None)
        return [item.name for item in current.items] if current else None

    @grocery_list.setter
    def grocery_list(self, values):
        self._current_grocery_list().items = [GroceryItem(name=str(value)) for value in (values or [])]

    def _current_grocery_list(self):
        current = next((item for item in self.grocery_lists if item.is_current), None)
        if current is None:
            current = GroceryList(user_id=self.user_id, is_current=True)
            self.grocery_lists.append(current)
        return current

    def log_creation(self):
        return None


class Meal(Base):
    __tablename__ = "meals"

    id = Column(Integer, primary_key=True)
    nutrition_plan_id = Column(Integer, ForeignKey("nutrition_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    meal_date = Column(Date, nullable=False, index=True)
    meal_type = Column(String(30), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    nutrition_plan = relationship("WeeklyMealPlan", back_populates="meals")
    items = relationship("MealItem", back_populates="meal", cascade="all, delete-orphan")


class MealItem(Base):
    __tablename__ = "meal_items"

    id = Column(Integer, primary_key=True)
    meal_id = Column(Integer, ForeignKey("meals.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    calories = Column(Integer, nullable=True)
    details = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    meal = relationship("Meal", back_populates="items")


class GroceryList(Base):
    __tablename__ = "grocery_lists"

    id = Column(Integer, primary_key=True)
    nutrition_plan_id = Column(Integer, ForeignKey("nutrition_plans.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    shop_number = Column(String(20), nullable=True)
    is_current = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    nutrition_plan = relationship("WeeklyMealPlan", back_populates="grocery_lists")
    items = relationship("GroceryItem", back_populates="grocery_list", cascade="all, delete-orphan")


class GroceryItem(Base):
    __tablename__ = "grocery_items"

    id = Column(Integer, primary_key=True)
    grocery_list_id = Column(Integer, ForeignKey("grocery_lists.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    quantity = Column(String(100), nullable=True)
    category = Column(String(100), nullable=True)
    is_checked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    grocery_list = relationship("GroceryList", back_populates="items")
