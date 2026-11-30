from typing import List, Dict, Any, Optional
from app.models.entities import Recipe, Product
from app.services.recipe_engine import generate_meal_plan_engine


def generate_meal_plan_for_user(
    recipes: List[Recipe],
    products_by_code: Dict[str, Product],
    pantry_by_code: Dict[str, float],
    dietary_tags: Optional[List[str]] = None,
    allergies: Optional[List[str]] = None,
    weekly_budget_kzt: float = 50000.0,
    days: int = 7,
    meals_per_day: int = 3,
    household_size: int = 1,
) -> Dict[str, Any]:
    res = generate_meal_plan_engine(
        recipes=recipes,
        products_by_code=products_by_code,
        pantry_by_code=pantry_by_code,
        dietary_tags=dietary_tags or [],
        allergies=allergies or [],
        weekly_budget_kzt=weekly_budget_kzt,
        days=days,
        meals_per_day=meals_per_day,
        household_size=household_size,
    )
    return {
        "total_cost_kzt": res.total_cost_kzt,
        "within_budget": res.within_budget,
        "warning_message": res.warning_message,
        "days_plan": res.days_plan,
        "shopping_list": res.shopping_list,
        "pantry_usage_ratio": res.pantry_usage_ratio,
        "matched_recipes_count": res.matched_recipes_count,
    }