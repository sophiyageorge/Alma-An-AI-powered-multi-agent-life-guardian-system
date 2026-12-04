from typing import Dict


def build_nutrition_prompt(
    user_profile: Dict,
    day_number: int
) -> str:
    """
    Builds a prompt for generating one day of a nutrition plan.
    """

    calories = user_profile.get("calories")
    diet = user_profile.get("diet")
    goal = user_profile.get("goal")
    region = user_profile.get("region")
    restrictions = user_profile.get("restrictions")
    meal_type = user_profile.get("meal_type")
    preparation_instructions = user_profile.get("preparation_instructions") or "None specified"

    return f"""
You are a professional dietitian and nutritionist.

Create a personalized meal plan for DAY {day_number} ONLY.

USER PROFILE
============

Daily calorie target: {calories} kcal

Diet type:
{diet}

Goal:
{goal}

Cuisine region:
{region}

Dietary restrictions:
{restrictions}

Meal preference:
{meal_type}

Additional preparation instructions:
{preparation_instructions}


MEAL PLAN REQUIREMENTS
======================

1. Generate meals for Day {day_number} only.

2. Include:
   - Breakfast
   - Lunch
   - Dinner
   - Snacks
   Each category must contain at least one meal. Never return an empty array for any category.

3. The total calories for the entire day
   must equal exactly {calories} kcal.

4. The daily calorie total includes:
   Breakfast + Lunch + Dinner + Snacks.

5. Every meal must contain these fields:

   "name"
   "quantity"
   "ingredients"
   "calories"
   "steps"

6. "quantity" must be measurable.

   Good examples:
   "3 idlis"
   "200g rice"
   "1 cup dal"
   "2 eggs"

   Never use:
   "1 serving"

7. Every ingredient must contain:

   "item"
   "quantity"
   "calories"

8. The meal's "calories" value must equal
   the sum of the calories of all ingredients.

9. All calorie values must be numeric.

10. Meals must be culturally appropriate
    for {region}.

11. Respect all dietary restrictions.

12. Each meal must contain clear preparation/cooking steps. Follow the user's
    requested number and detail level when specified above; otherwise provide 4-6 steps.


STRICT JSON OUTPUT
==================

Return ONLY one valid JSON object.

DO NOT:
- use Markdown
- use ```json
- add explanations
- add comments
- add text before the JSON
- add text after the JSON

Use exactly this structure:

{{
    "day_{day_number}": {{
        "breakfast": [
            {{
                "name": "Example Breakfast",
                "quantity": "1 bowl",
                "ingredients": [
                    {{
                        "item": "Breakfast ingredient",
                        "quantity": "1 portion",
                        "calories": 400
                    }}
                ],
                "calories": 400,
                "steps": ["Prepare the ingredients.", "Cook the meal.", "Serve fresh."]
            }}
        ],
        "lunch": [
            {{
                "name": "Example Lunch",
                "quantity": "1 plate",
                "ingredients": [{{"item": "Lunch ingredient", "quantity": "1 portion", "calories": 600}}],
                "calories": 600,
                "steps": ["Prepare the ingredients.", "Cook the meal.", "Serve fresh."]
            }}
        ],
        "dinner": [
            {{
                "name": "Example Dinner",
                "quantity": "1 plate",
                "ingredients": [{{"item": "Dinner ingredient", "quantity": "1 portion", "calories": 600}}],
                "calories": 600,
                "steps": ["Prepare the ingredients.", "Cook the meal.", "Serve fresh."]
            }}
        ],
        "snacks": [
            {{
                "name": "Example Snack",
                "quantity": "1 portion",
                "ingredients": [{{"item": "Snack ingredient", "quantity": "1 portion", "calories": 200}}],
                "calories": 200,
                "steps": ["Prepare the ingredients.", "Serve fresh."]
            }}
        ]
    }}
}}

The example calorie values add up to 1800 kcal only as an illustration. Replace them with values that make all four meal categories add up exactly to the user's {calories} kcal target.


FINAL VERIFICATION
==================

Before returning the response:

1. Verify that:

   Breakfast calories
   + Lunch calories
   + Dinner calories
   + Snacks calories

   = exactly {calories} kcal.

2. Verify that every meal's calories
   equal the sum of its ingredient calories.

3. Verify that every meal contains:
   name
   quantity
   ingredients
   calories
   steps

4. Verify that every ingredient contains:
   item
   quantity
   calories

5. Verify that the response is valid JSON.

6. Verify that breakfast, lunch, dinner, and snacks are all present and each array contains at least one meal.

7. Verify that the top-level key is:

   "day_{day_number}"

Return ONLY the JSON object.
"""

# from typing import Dict

# def build_nutrition_prompt(user_profile: Dict, day_number: int) -> str:
#     """
#     Builds a prompt for a single day to stay within token limits 
#     and ensure valid JSON output.
#     """
#     return f"""
# You are a professional dietitian and nutritionist.
# Create a personalized meal plan for **DAY {day_number} ONLY** based on the profile below.

# ------------------------
# USER PROFILE (Target Day: {day_number})
# ------------------------
# Daily Calorie Target: {user_profile.get('calories')} kcal
# Diet Type: {user_profile.get('diet')}
# Goal: {user_profile.get('goal')}
# Cuisine Region: {user_profile.get('region')}
# Dietary Restrictions: {user_profile.get('restrictions')}
# Meal Preference: {user_profile.get('meal_type')}

# ------------------------
# MEAL PLAN REQUIREMENTS
# ------------------------
# 1. Total calories for Day {day_number} must exactly equal {user_profile.get('calories')} kcal.
# 2. Include Breakfast, Lunch, Dinner and Snacks.
# 3. Each meal MUST contain these specific fields:
#    - "name": Food name
#    - "quantity": Measurable amount (e.g., "3 idlis", "200g rice", "1 cup dal"). NEVER use "1 serving".
#    - "ingredients": List of items with specific quantity and calories.
#    - "calories": Numeric total for that meal.
#    - "steps": List of 4-6 detailed cooking steps.
# 4. Meals must be culturally relevant to {user_profile.get('region')} and respect all dietary restrictions.

# ------------------------
# STRICT JSON OUTPUT FORMAT
# ------------------------
# Return ONLY valid JSON. No conversational text, no markdown code blocks.
# The structure must be:

# {{
#   "day_{day_number}": {{
#     "breakfast": [
#       {{
#         "name": "Example Name",
#         "quantity": "3 pieces",
#         "ingredients": [
#           {{ "item": "Ingredient A", "quantity": "50g", "calories": 100 }}
#         ],
#         "calories": 100,
#         "steps": ["Step 1...", "Step 2..."]
#       }}
#     ],
#     "lunch": [],
#     "dinner": [],
#     "snacks": []
#   }}
# }}

# # FINAL VERIFICATION RULES:
# # - Day {day_number} total (Breakfast + Lunch + Dinner) MUST = {user_profile.get('calories')}.
# # - Each meal's calorie field MUST = the sum of its ingredients' calories.
# # - If the math is wrong, recalculate before outputting.
# # - Output ONLY the JSON object.
# """
