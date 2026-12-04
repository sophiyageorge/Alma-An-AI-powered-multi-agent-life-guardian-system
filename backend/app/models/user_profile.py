from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy.types import JSON

from app.database import Base


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    phone_number = Column(String(20), nullable=True)
    calories = Column(Integer, default=1800, nullable=False)
    diet = Column(String(50), default="vegetarian", nullable=False)
    goal = Column(String(50), default="weight loss", nullable=False)
    region = Column(String(50), default="Kerala", nullable=False)
    meal_type = Column(String(50), default="home food", nullable=False)
    restrictions = Column(JSON, default=list, nullable=False)
    preparation_instructions = Column(Text, default="", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    user = relationship("User", back_populates="profile")
