"""Journal and structured mood-analysis persistence."""
from __future__ import annotations

import json

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.sql import func
from sqlalchemy.types import JSON

from app.database import Base


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True)
    journal_text = Column(Text, nullable=False)
    language = Column(String(10), default="en", nullable=False)
    duration = Column(Float, nullable=True)
    mood_data = Column(JSON, nullable=False, default=dict)
    date_created = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    @property
    def llm_response(self) -> str:
        """Legacy response projection; structured mood data is canonical."""
        return json.dumps(self.mood_data or {})

    @llm_response.setter
    def llm_response(self, value: str) -> None:
        try:
            self.mood_data = json.loads(value) if isinstance(value, str) else (value or {})
        except (TypeError, ValueError):
            self.mood_data = {
                "analysis": {},
                "response": {"acknowledgment": "Reflection saved.", "suggestions": []},
            }
