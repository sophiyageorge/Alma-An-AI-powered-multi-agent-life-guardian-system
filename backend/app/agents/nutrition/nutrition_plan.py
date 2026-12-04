import logging
import json
import hashlib

from sqlalchemy.orm import Session

from app.agents.nutrition.prompt import build_nutrition_prompt
from app.llm.llm_client import llm
from app.schemas.agent_outputs import NutritionPlanOutput
from app.models.nutrition_response_cache import NutritionResponseCache


logger = logging.getLogger(__name__)
_MEAL_TYPES = ("breakfast", "lunch", "dinner", "snacks")


def _missing_meal_types(day_data: dict, day_number: int) -> list[str]:
    """Return missing or empty meal categories for a single generated day."""
    try:
        output = NutritionPlanOutput.from_llm(day_data)
    except Exception:
        return list(_MEAL_TYPES)
    day_key = f"day_{day_number}"
    if set(output.days) != {day_key}:
        return list(_MEAL_TYPES)
    day = output.days[day_key]
    return [meal_type for meal_type in _MEAL_TYPES if not getattr(day, meal_type)]


def _has_starter_fallback(day_data: dict) -> bool:
    return any(
        "Starter fallback while Alma retries personalized generation." in (meal.dietary_notes or "")
        for day in day_data.values()
        for meal_type in _MEAL_TYPES
        for meal in getattr(day, meal_type, [])
    )


def _starter_day(day: int, calories: int | None) -> dict:
    """Return a schema-valid fallback when a provider response is unusable.

    The fallback is deliberately labelled in its dietary notes so it is never
    mistaken for a completed personalized generation.
    """
    target = calories or 1800
    portions = [("Vegetable oats", "1 bowl", 400), ("Rice and dal", "1 plate", 600), ("Vegetable soup with roti", "1 bowl", 500), ("Fruit and nuts", "1 small bowl", max(0, target - 1500))]
    meals = {}
    for meal_type, (name, quantity, meal_calories) in zip(("breakfast", "lunch", "dinner", "snacks"), portions):
        meals[meal_type] = [{
            "name": name,
            "quantity": quantity,
            "ingredients": [{"item": name, "quantity": quantity, "calories": meal_calories}],
            "calories": meal_calories,
            "steps": ["Prepare fresh ingredients.", "Cook until ready.", "Serve warm."],
            "dietary_notes": "Starter fallback while Alma retries personalized generation.",
        }]
    return {f"day_{day}": meals}


def _repair_common_meal_fields(day_data: dict) -> dict:
    """Fill safe, derivable omissions before validating an otherwise usable day."""
    for meals in day_data.values():
        if not isinstance(meals, dict):
            continue
        for meal_list in meals.values():
            if not isinstance(meal_list, list):
                continue
            for meal in meal_list:
                if not isinstance(meal, dict):
                    continue
                ingredients = meal.get("ingredients")
                if meal.get("calories") is None and isinstance(ingredients, list) and ingredients:
                    ingredient_calories = [item.get("calories") for item in ingredients if isinstance(item, dict)]
                    if len(ingredient_calories) == len(ingredients) and all(
                        isinstance(value, (int, float)) and value >= 0
                        for value in ingredient_calories
                    ):
                        meal["calories"] = round(sum(ingredient_calories))
                if not meal.get("steps"):
                    name = meal.get("name", "the meal")
                    quantity = meal.get("quantity", "the listed portions")
                    meal["steps"] = [
                        "Wash and prepare the ingredients.",
                        f"Measure {quantity} of {name} ingredients.",
                        "Cook or assemble the ingredients until ready.",
                        "Serve fresh and follow any dietary restrictions.",
                    ]
    return day_data


def generate_nutrition_plan(user_profile, db: Session | None = None):
    """
    Generates a 7-day nutrition plan.

    Each day is generated independently to:
    - reduce prompt size
    - reduce token usage
    - make failures easier to recover from
    - keep each LLM request manageable
    """

    prompts = [build_nutrition_prompt(user_profile, day_number=day) for day in range(1, 8)]
    prompt_hash = hashlib.sha256("\n---DAY---\n".join(prompts).encode("utf-8")).hexdigest()
    master_meal_plan = {}
    if db is not None:
        cached = db.get(NutritionResponseCache, prompt_hash)
        if cached:
            try:
                cached_payload = json.loads(cached.response_json)
                cached_plan = NutritionPlanOutput.from_llm(cached_payload)
                master_meal_plan = {}
                incomplete_days = []
                for day_number in range(1, 8):
                    day_key = f"day_{day_number}"
                    day = cached_plan.days.get(day_key)
                    if day is None:
                        incomplete_days.append(day_number)
                        continue
                    day_data = {day_key: day.model_dump(mode="json")}
                    if _missing_meal_types(day_data, day_number) or _has_starter_fallback({day_key: day}):
                        incomplete_days.append(day_number)
                    else:
                        master_meal_plan[day_key] = day_data[day_key]

                if not incomplete_days:
                    logger.info("Complete nutrition response cache hit | prompt_hash=%s", prompt_hash[:12])
                    return cached.response_json
                logger.info(
                    "Nutrition cache is missing one or more meal types; regenerating affected days only | days=%s | prompt_hash=%s",
                    incomplete_days, prompt_hash[:12],
                )
            except Exception:
                logger.warning("Ignoring invalid nutrition cache entry | prompt_hash=%s", prompt_hash[:12])
                db.delete(cached)
                db.commit()
                master_meal_plan = {}

    logger.info(
        "Starting 7-day nutrition plan generation | "
        f"Goal={user_profile.get('goal')}"
    )

    for day in range(1, 8):

        if f"day_{day}" in master_meal_plan:
            logger.info("Using complete cached nutrition data for Day %s", day)
            continue

        logger.info(
            f"Generating nutrition plan for Day {day}..."
        )

        prompt = prompts[day - 1]

        # ==========================================
        # FIRST ATTEMPT
        # ==========================================

        try:

            response_str = llm.invoke(prompt)

            logger.info(
                f"Day {day} raw response: "
                f"{response_str[:500]}"
            )

            day_data = json.loads(response_str)

            if not isinstance(day_data, dict):
                raise ValueError(
                    f"Day {day} response is not a JSON object"
                )

            day_data = _repair_common_meal_fields(day_data)

            # Validate each day before accepting it. This allows the existing
            # corrective retry to repair a single incomplete model response.
            missing_types = _missing_meal_types(day_data, day)
            if missing_types:
                raise ValueError(f"Day {day} is missing meal types: {', '.join(missing_types)}")

            master_meal_plan.update(day_data)

            logger.info(
                f"Day {day} successfully integrated"
            )

            continue

        except (json.JSONDecodeError, ValueError) as e:

            logger.warning(
                f"Invalid JSON received for Day {day}: {e}"
            )

        except Exception as e:

            logger.error(
                f"Error generating Day {day}: {e}"
            )
            # Continue to the corrective retry below. A transient provider
            # error should not discard the rest of the user's weekly plan.

        # ==========================================
        # RETRY
        # ==========================================

        logger.info(
            f"Retrying nutrition generation for Day {day}..."
        )

        retry_prompt = f"""
{prompt}

IMPORTANT CORRECTION:

Your previous response was invalid or incomplete.

Generate the same Day {day} nutrition plan again.
Include at least one meal for each of breakfast, lunch, dinner, and snacks. Do not return an empty list for any meal type.

STRICT RULES:
- Return ONLY one valid JSON object.
- No Markdown.
- No ```json.
- No explanations.
- No comments.
- No text before or after the JSON.
- Make sure all JSON brackets are correctly closed.
- Make sure all property names use double quotes.
- Make sure all string values use double quotes.
- Make sure calorie values are numeric.
"""

        try:

            retry_response = llm.invoke(
                retry_prompt
            )

            logger.info(
                f"Day {day} retry response: "
                f"{retry_response[:500]}"
            )

            day_data = json.loads(
                retry_response
            )

            if not isinstance(day_data, dict):
                raise ValueError(
                    f"Day {day} retry response "
                    f"is not a JSON object"
                )

            day_data = _repair_common_meal_fields(day_data)

            missing_types = _missing_meal_types(day_data, day)
            if missing_types:
                raise ValueError(f"Day {day} is still missing meal types after retry: {', '.join(missing_types)}")

            master_meal_plan.update(
                day_data
            )

            logger.info(
                f"Day {day} successfully integrated "
                f"after retry"
            )

        except Exception as e:

            logger.error(
                f"Day {day} failed after retry: {e}"
            )

            logger.warning("Using starter fallback for Day %s after provider retries", day)
            master_meal_plan.update(_starter_day(day, user_profile.get("calories")))

    # ==========================================
    # FINAL VALIDATION
    # ==========================================

    expected_days = {
        f"day_{day}"
        for day in range(1, 8)
    }

    generated_days = set(
        master_meal_plan.keys()
    )

    missing_days = expected_days - generated_days

    if missing_days:

        raise RuntimeError(
            f"Nutrition plan is incomplete. "
            f"Missing days: {sorted(missing_days)}"
        )

    logger.info(
        "7-day nutrition plan generated successfully"
    )

    # Database stores JSON as TEXT
    response_json = json.dumps(
        master_meal_plan,
        ensure_ascii=False
    )
    if db is not None:
        has_fallback = any(
            _has_starter_fallback({day_key: NutritionPlanOutput.from_llm({day_key: day_data}).days[day_key]})
            for day_key, day_data in master_meal_plan.items()
        )
        if not has_fallback:
            db.merge(NutritionResponseCache(prompt_hash=prompt_hash, response_json=response_json))
            db.commit()
            logger.info("Saved nutrition response to cache | prompt_hash=%s", prompt_hash[:12])
    return response_json
# import logging
# import json
# from app.agents.nutrition.prompt import build_nutrition_prompt
# from app.llm.llm_client import llm

# logger = logging.getLogger(__name__)

# def generate_nutrition_plan(user_profile):
#     """
#     Generates a 7-day meal plan by calling the LLM individually for each day.
#     This prevents 'Request Too Large' errors and ensures valid JSON structure.
#     """
#     master_meal_plan = {}

#     logger.info(f"Starting 7-day nutrition plan generation for Goal: {user_profile.get('goal')}")

#     for day in range(1, 8):
#         logger.info(f"Generating plan for Day {day}...")
        
#         # 1. Build prompt for the specific day
#         # Ensure your build_nutrition_prompt function accepts 'day_number' as an argument
#         prompt = build_nutrition_prompt(user_profile, day_number=day)

#         try:
#             # 2. Invoke LLM for the single day
#             response_str = llm.invoke(prompt)

#             # 3. Parse string to dictionary
#             # Note: GroqLLM now uses response_format={"type": "json_object"}, 
#             # so it should return a clean JSON string.
#             day_data = json.loads(response_str)

#             # 4. Merge into master plan
#             master_meal_plan.update(day_data)
            
#             logger.info(f"Successfully integrated Day {day}")

#         except json.JSONDecodeError as e:
#             logger.error(f"JSON Parsing failed for Day {day}: {str(e)}")
#             # Optional: You could implement a single retry here if a day fails
#             continue 
#         except Exception as e:
#             logger.error(f"Unexpected error on Day {day}: {str(e)}")
#             raise RuntimeError(f"Failed to generate full plan at Day {day}")

#     # Return the combined 7-day plan as a dictionary (or json.dumps if you need a string)
#     logger.info("7-day nutrition plan generation complete")
    
#     # so the database can save it as TEXT
#     return json.dumps(master_meal_plan)
