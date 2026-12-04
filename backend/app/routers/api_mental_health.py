from datetime import datetime, time, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.agents.mental_health_agent.prompt import build_mental_health_prompt
from app.core.logging_config import setup_logger
from app.crud.mental_health import get_today_journal
from app.llm.llm_client import llm
from app.models.user import User
from app.repositories.domain import MentalHealthRepository
from app.routers.api_serializers import mental_health_response
from app.schemas.api_responses import MentalHealthResponse, Page
from app.services.persistence import save_mood_record

router = APIRouter(prefix="/api/mental-health", tags=["API Mental Health"])
logger = setup_logger(__name__)


class JournalSubmission(BaseModel):
    journal_text: str = Field(min_length=3, max_length=10000)
    mood: str | None = Field(default=None, max_length=40)


@router.post("/journal", response_model=MentalHealthResponse, status_code=status.HTTP_201_CREATED)
def submit_journal(
    submission: JournalSubmission,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    journal_text = submission.journal_text.strip()
    if len(journal_text) < 3:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Write a little more before submitting.")
    prompt_text = journal_text
    if submission.mood:
        prompt_text = f"The user says they feel {submission.mood}. Their reflection: {journal_text}"
    try:
        llm_output = llm.invoke(build_mental_health_prompt(prompt_text))
        existing = get_today_journal(db, current_user.user_id)
        entry = save_mood_record(
            db=db,
            user_id=current_user.user_id,
            journal_id=existing.id if existing else None,
            journal_text=journal_text,
            llm_output=llm_output,
        )
        return mental_health_response(entry)
    except Exception as exc:
        logger.exception("Text journal processing failed | user_id=%s", current_user.user_id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Alma could not generate a reflection right now. Please try again.",
        ) from exc


@router.get("/today", response_model=MentalHealthResponse)
def get_today(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    start = datetime.combine(datetime.now(timezone.utc).date(), time.min, tzinfo=timezone.utc)
    entry = MentalHealthRepository.today(db, current_user.user_id, start, start + timedelta(days=1))
    if not entry:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No mental health record for today")
    return mental_health_response(entry)


@router.get("/history", response_model=Page[MentalHealthResponse])
def get_history(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), start_at: datetime | None = None, end_at: datetime | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    entries, total = MentalHealthRepository.history(db, current_user.user_id, offset, limit, start_at, end_at)
    return Page(items=[mental_health_response(entry) for entry in entries], offset=offset, limit=limit, total=total)
