from sqlalchemy import Column, DateTime, String, Text
from sqlalchemy.sql import func

from app.database import Base


class NutritionResponseCache(Base):
    """Persist complete, validated nutrition generations by prompt fingerprint."""

    __tablename__ = "nutrition_response_cache"

    prompt_hash = Column(String(64), primary_key=True)
    response_json = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
