import json

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime, timedelta, timezone
from typing import Dict

from app.database import SessionLocal, get_db
from app.dependencies import get_current_user
from app.crud import user_profile as crud
from app.models.user import User
from app.models.weekly_meal_plan import GroceryItem, GroceryList, Meal, MealItem, WeeklyMealPlan
from app.agents.nutrition.nutrition_plan import generate_nutrition_plan
from app.orchestrator.store import orchestrator_store
from app.schemas.agent_outputs import NutritionPlanOutput
from app.schemas.user_profile import (
    UserProfileCreate,
    UserProfileUpdate,
    UserProfileResponse,
)
from app.core.logging_config import setup_logger, setup_nutrition_refresh_logger
from app.services.generation_guard import generate_if_needed

logger = setup_logger(__name__)
refresh_logger = setup_nutrition_refresh_logger()

router = APIRouter(prefix="/profile", tags=["User Profile"])
nutrition_refresh_status: dict[int, str] = {}


def _grocery_category(item_name: str) -> str:
    name = item_name.casefold()
    categories = {
        "Produce": ("apple", "banana", "berry", "berries", "fruit", "vegetable", "tomato", "onion", "potato", "spinach", "carrot", "pepper", "lettuce", "cucumber", "garlic", "ginger", "lemon", "lime", "herb", "cilantro", "coriander leaves"),
        "Meat & Seafood": ("chicken", "beef", "pork", "fish", "salmon", "tuna", "shrimp", "prawn", "mutton", "lamb", "turkey"),
        "Dairy & Eggs": ("milk", "cheese", "yogurt", "yoghurt", "butter", "cream", "paneer", "egg"),
        "Grains & Bakery": ("rice", "bread", "flour", "oat", "pasta", "noodle", "cereal", "quinoa", "atta", "roti", "wrap"),
        "Pantry": ("lentil", "dal", "bean", "chickpea", "oil", "salt", "sugar", "spice", "cumin", "turmeric", "chili", "chilli", "cinnamon", "curry powder", "sauce", "vinegar", "nut", "seed", "honey"),
    }
    for category, keywords in categories.items():
        if any(keyword in name for keyword in keywords):
            return category
    return "Other"


@router.post("/", response_model=UserProfileResponse)
def create_profile(
    profile: UserProfileCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserProfileResponse:
    """
    Create a new user profile.

    Args:
        profile (UserProfileCreate): User profile data.
        db (Session, optional): SQLAlchemy DB session. Defaults to Depends(get_db).

    Returns:
        UserProfileResponse: Created user profile.
    """
    if profile.user_id != current_user.user_id:
        raise HTTPException(status_code=403, detail="Cannot create another user's profile")
    try:
        logger.info("Creating new user profile | email=%s", profile.email)
        created_profile = crud.create_profile(db, profile)
        logger.info("Profile created successfully | user_id=%s", created_profile.user_id)
        return created_profile
    except Exception as e:
        logger.exception("Error creating profile | email=%s", profile.email)
        raise HTTPException(status_code=500, detail="Failed to create user profile") from e


@router.get("/{user_id}", response_model=UserProfileResponse)
def get_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserProfileResponse:
    """
    Retrieve a user profile by ID.

    Args:
        user_id (int): ID of the user.
        db (Session, optional): SQLAlchemy DB session. Defaults to Depends(get_db).

    Returns:
        UserProfileResponse: User profile data.
    """
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Profile not found")
    logger.info("Fetching profile | user_id=%s", user_id)
    profile = crud.get_profile(db, user_id)
    if not profile:
        logger.warning("Profile not found | user_id=%s", user_id)
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


def _regenerate_weekly_plan(user_id: int) -> None:
    """Regenerate the current meal plan off the profile-update request path."""
    db = SessionLocal()
    try:
        profile = crud.get_profile(db, user_id)
        week_plan = (
            db.query(WeeklyMealPlan)
            .filter(WeeklyMealPlan.user_id == user_id)
            .order_by(WeeklyMealPlan.created_at.desc())
            .first()
        )
        if not profile or not week_plan:
            refresh_logger.error("Refresh stopped: profile or saved plan missing | user_id=%s", user_id)
            nutrition_refresh_status[user_id] = "failed"
            return

        user_profile_dict = profile.__dict__
        generation = generate_if_needed(
            key=f"nutrition:{user_id}",
            existing=week_plan,
            is_stale=True,
            generator=lambda: generate_nutrition_plan(user_profile_dict, db=db),
            max_attempts=1,
        )
        if generation.status in {"generating", "failed"}:
            refresh_logger.error(
                "Refresh generation did not complete | user_id=%s status=%s error=%r",
                user_id, generation.status, generation.error,
            )
            nutrition_refresh_status[user_id] = "failed"
            return

        plan_output = NutritionPlanOutput.from_llm(json.loads(generation.value))
        contains_fallback = any(
            "Starter fallback while Alma retries personalized generation."
            in (meal.dietary_notes or "")
            for day in plan_output.days.values()
            for meal_type in ("breakfast", "lunch", "dinner", "snacks")
            for meal in getattr(day, meal_type)
        )
        if contains_fallback:
            nutrition_refresh_status[user_id] = "failed"
            refresh_logger.error(
                "Refresh returned fallback meals; retaining previous plan | user_id=%s",
                user_id,
            )
            return

        now = datetime.now(timezone.utc)
        week_plan.calories = user_profile_dict.get("calories")
        week_plan.diet = user_profile_dict.get("diet")
        week_plan.region = user_profile_dict.get("region")
        week_plan.restrictions = user_profile_dict.get("restrictions")
        week_plan.goal = user_profile_dict.get("goal")
        week_plan.plan_data = plan_output.as_plan_data()
        week_plan.is_approved = False
        week_plan.created_at = now
        week_plan.meals.clear()

        grocery_quantities: dict[str, tuple[str, list[str]]] = {}
        for day_key, day in plan_output.days.items():
            try:
                day_offset = max(0, int(day_key.removeprefix("day_")) - 1)
            except ValueError:
                continue
            meal_date = week_plan.week_start + timedelta(days=day_offset)
            for meal_type, entries in day.model_dump().items():
                if not entries:
                    continue
                meal = Meal(user_id=user_id, meal_date=meal_date, meal_type=meal_type)
                for entry in entries:
                    ingredients = entry.pop("ingredients")
                    meal.items.append(MealItem(
                        name=entry["name"],
                        calories=entry["calories"],
                        details={**entry, "ingredients": ingredients},
                    ))
                    for ingredient in ingredients:
                        item_name = ingredient["item"].strip()
                        if not item_name:
                            continue
                        quantities = grocery_quantities.setdefault(
                            item_name.casefold(), (item_name, [])
                        )[1]
                        quantity = ingredient["quantity"].strip()
                        if quantity and quantity not in quantities:
                            quantities.append(quantity)
                week_plan.meals.append(meal)

        grocery_list = next((item for item in week_plan.grocery_lists if item.is_current), None)
        if grocery_list is None:
            grocery_list = GroceryList(user_id=user_id, is_current=True)
            week_plan.grocery_lists.append(grocery_list)
        grocery_list.shop_number = None
        grocery_list.updated_at = now
        grocery_list.items = [
            GroceryItem(
                name=name,
                quantity=" + ".join(quantities) or None,
                category=_grocery_category(name),
                is_checked=False,
            )
            for name, quantities in grocery_quantities.values()
        ]

        db.commit()
        db.refresh(week_plan)

        state: Dict = orchestrator_store.get(user_id, {})
        state["nutrition_plan"] = {
            "id": week_plan.id,
            "created_date": week_plan.created_at,
            "calories_per_day": week_plan.calories,
            "diet": week_plan.diet,
            "region": week_plan.region,
            "restrictions": week_plan.restrictions,
            "goal": week_plan.goal,
            "meal_plan_text": week_plan.meal_plan_text,
            "is_approved": week_plan.is_approved,
        }
        orchestrator_store[user_id] = state
        nutrition_refresh_status[user_id] = "completed"
        refresh_logger.info("Background meal plan refresh completed | plan_id=%s | user_id=%s", week_plan.id, user_id)
    except Exception:
        db.rollback()
        nutrition_refresh_status[user_id] = "failed"
        refresh_logger.exception("Background meal plan refresh failed | user_id=%s", user_id)
    finally:
        db.close()


@router.put("/{user_id}", response_model=UserProfileResponse)
def update_profile(
    user_id: int,
    profile: UserProfileUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UserProfileResponse:
    """
    Update a user profile and regenerate weekly nutrition plan.

    Steps:
    1. Update user profile in the database.
    2. Generate updated nutrition plan using NutritionAgent.
    3. Update the current week's weekly meal plan.
    4. Update orchestrator state for LangGraph.

    Args:
        user_id (int): ID of the user.
        profile (UserProfileUpdate): Profile data to update.
        db (Session, optional): SQLAlchemy DB session. Defaults to Depends(get_db).

    Raises:
        HTTPException: If user profile or weekly meal plan not found.
        NutritionAgentError: If nutrition plan generation fails.

    Returns:
        UserProfileResponse: Updated user profile.
    """
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Profile not found")
    logger.info("Updating profile | user_id=%s", user_id)

    previous_profile = crud.get_profile(db, user_id)
    if not previous_profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    changed_fields = profile.model_dump(exclude_unset=True)
    plan_inputs_changed = any(
        field in {"calories", "diet", "goal", "region", "restrictions", "meal_type", "preparation_instructions"}
        and getattr(previous_profile, field) != value
        for field, value in changed_fields.items()
    )

    # Update profile in DB
    updated_profile = crud.update_profile(db, user_id, profile)
    if not updated_profile:
        logger.warning("Profile not found for update | user_id=%s", user_id)
        raise HTTPException(status_code=404, detail="Profile not found")

    if not plan_inputs_changed:
        logger.info("Profile update does not affect nutrition inputs; retaining current plan | user_id=%s", user_id)
        return updated_profile

    nutrition_refresh_status[user_id] = "running"
    background_tasks.add_task(_regenerate_weekly_plan, user_id)
    logger.info("Profile saved; scheduled background meal plan refresh | user_id=%s", user_id)

    return updated_profile


@router.get("/{user_id}/nutrition-refresh-status")
def get_nutrition_refresh_status(
    user_id: int,
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """Return the current status of this user's background plan refresh."""
    if current_user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Cannot access another user's plan status")
    return {"status": nutrition_refresh_status.get(user_id, "idle")}


@router.post("/{user_id}/nutrition-refresh", status_code=202)
def request_nutrition_refresh(
    user_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
) -> dict[str, str]:
    """Schedule a fresh weekly plan using the user's saved preferences."""
    if current_user.user_id != user_id:
        raise HTTPException(status_code=403, detail="Cannot refresh another user's plan")
    nutrition_refresh_status[user_id] = "running"
    background_tasks.add_task(_regenerate_weekly_plan, user_id)
    logger.info("Scheduled requested meal plan refresh | user_id=%s", user_id)
    return {"status": "running"}


@router.delete("/{user_id}")
def delete_profile(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """
    Delete a user profile by ID.

    Args:
        user_id (int): ID of the user.
        db (Session, optional): SQLAlchemy DB session. Defaults to Depends(get_db).

    Raises:
        HTTPException: If profile not found.

    Returns:
        dict: Success message.
    """
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="Profile not found")
    logger.info("Deleting profile | user_id=%s", user_id)
    try:
        deleted = crud.delete_profile(db, user_id)
        if not deleted:
            logger.warning("Profile not found for deletion | user_id=%s", user_id)
            raise HTTPException(status_code=404, detail="Profile not found")
        logger.info("Profile deleted successfully | user_id=%s", user_id)
        return {"message": "Profile deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Failed to delete profile | user_id=%s", user_id)
        raise HTTPException(status_code=500, detail="Failed to delete profile") from e
