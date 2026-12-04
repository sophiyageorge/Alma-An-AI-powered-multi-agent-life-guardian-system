from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models.user import User
from app.repositories.domain import GroceryRepository
from app.routers.api_serializers import grocery_response
from app.schemas.api_responses import GroceryListResponse, Page

router = APIRouter(prefix="/api/grocery", tags=["API Grocery"])


@router.get("/current", response_model=GroceryListResponse)
def get_current(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    grocery_list = GroceryRepository.current(db, current_user.user_id)
    if not grocery_list:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No current grocery list")
    return grocery_response(grocery_list)


@router.get("/history", response_model=Page[GroceryListResponse])
def get_history(offset: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), start_at: datetime | None = None, end_at: datetime | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lists, total = GroceryRepository.history(db, current_user.user_id, offset, limit, start_at, end_at)
    return Page(items=[grocery_response(grocery_list) for grocery_list in lists], offset=offset, limit=limit, total=total)
