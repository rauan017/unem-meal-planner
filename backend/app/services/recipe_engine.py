from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from app.models.entities import Recipe, Product


@dataclass
class GenerationResult:
    total_cost_kzt: float
    within_budget: bool
    warning_message: str
    days_plan: List[Dict[str, Any]]
    shopping_list: List[Dict[str, Any]]
    pantry_usage_ratio: float
    matched_recipes_count: int


def _normalize_list(items: Optional[List[str]]) -> List[str]:
    if not items:
        return []
    return [str(x).strip().lower() for x in items if str(x).strip()]


def _recipe_matches_constraints(
    recipe: Recipe,
    dietary_lower: List[str],
    allergies_lower: List[str],
) -> bool:
    recipe_tags = {str(t).strip().lower() for t in (recipe.tags or [])}
    ing_names = [str(i.get("name", "")).strip().lower() for i in (recipe.ingredients or [])]
    ing_codes = {str(i.get("product_code", "")).strip().upper() for i in (recipe.ingredients or [])}

    for allergen in allergies_lower:
        if any(allergen in name for name in ing_names):
            return False
        if allergen in {"peanuts", "peanut"} and ("P01_PEANUTS" in ing_codes or "peanut" in " ".join(ing_names)):
            return False
        if allergen in {"lactose", "dairy", "milk"} and ("P04" in ing_codes or "P15" in ing_codes):
            return False
        if allergen in {"eggs", "egg"} and "P03" in ing_codes:
            return False

    if "vegetarian" in dietary_lower and "vegetarian" not in recipe_tags:
        return False

    if "halal" in dietary_lower:
        forbidden_tokens = {"pork", "bacon", "ham", "alcohol", "wine", "beer"}
        if any(tok in name for tok in forbidden_tokens for name in ing_names):
            return False

    if "high protein" in dietary_lower or "high-protein" in dietary_lower:
        if "high-protein" not in recipe_tags and "high protein" not in recipe_tags and recipe.calories < 350:
            return False

    return True


def _scale_factor(servings: int, household_size: int) -> float:
    base_servings = max(int(servings or 1), 1)
    target_people = max(int(household_size or 1), 1)
    return round(target_people / base_servings, 3)


def _score_recipe(
    recipe: Recipe,
    pantry_by_code: Dict[str, float],
    products_by_code: Dict[str, Product],
    scale: float,
    dietary_lower: List[str],
) -> tuple[float, float, int]:
    ingredients = recipe.ingredients or []
    if not ingredients:
        return (0.0, 0.0, 0)

    matched_ingredients = 0
    missing_cost = 0.0

    for ing in ingredients:
        code = str(ing.get("product_code", "")).strip()
        needed = float(ing.get("amount", 0.0)) * scale
        available = float(pantry_by_code.get(code, 0.0))
        if available >= needed:
            matched_ingredients += 1
        else:
            deficit = max(0.0, needed - available)
            prod = products_by_code.get(code)
            if prod:
                missing_cost += deficit * float(prod.price_kzt)

    match_ratio = matched_ingredients / len(ingredients)
    recipe_tags = {str(t).strip().lower() for t in (recipe.tags or [])}

    pref_bonus = 0.0
    if ("high protein" in dietary_lower or "high-protein" in dietary_lower) and "high-protein" in recipe_tags:
        pref_bonus += 15.0
    if "vegetarian" in dietary_lower and "vegetarian" in recipe_tags:
        pref_bonus += 10.0

    score = (match_ratio * 100.0) + pref_bonus - (missing_cost / 100.0)
    return (round(score, 4), round(missing_cost, 2), matched_ingredients)


def generate_meal_plan_engine(
    recipes: List[Recipe],
    products_by_code: Dict[str, Product],
    pantry_by_code: Dict[str, float],
    dietary_tags: Optional[List[str]] = None,
    allergies: Optional[List[str]] = None,
    weekly_budget_kzt: float = 50000.0,
    days: int = 7,
    meals_per_day: int = 3,
    household_size: int = 1,
) -> GenerationResult:
    dietary_lower = _normalize_list(dietary_tags)
    allergies_lower = _normalize_list(allergies)

    eligible: List[tuple[float, float, Recipe, float]] = []
    for recipe in recipes:
        if not _recipe_matches_constraints(recipe, dietary_lower, allergies_lower):
            continue
        scale = _scale_factor(recipe.servings, household_size)
        score, missing_cost, _ = _score_recipe(
            recipe=recipe,
            pantry_by_code=pantry_by_code,
            products_by_code=products_by_code,
            scale=scale,
            dietary_lower=dietary_lower,
        )
        eligible.append((score, missing_cost, recipe, scale))

    eligible.sort(key=lambda item: (-item[0], item[1], item[2].code))

    if not eligible:
        return GenerationResult(
            total_cost_kzt=0.0,
            within_budget=True,
            warning_message="No recipes matched all dietary and allergy restrictions.",
            days_plan=[],
            shopping_list=[],
            pantry_usage_ratio=0.0,
            matched_recipes_count=0,
        )

    all_slots = ["breakfast", "lunch", "dinner", "snack"]
    active_slots = all_slots[: max(1, min(meals_per_day, len(all_slots)))]

    initial_pantry = {k: float(v) for k, v in pantry_by_code.items() if float(v) > 0}
    running_pantry = dict(initial_pantry)
    missing_totals: Dict[str, Dict[str, Any]] = {}
    days_plan: List[Dict[str, Any]] = []
    total_shopping_cost = 0.0
    used_recipe_history: List[str] = []

    for day_idx in range(1, max(1, days) + 1):
        day_meals = []
        day_cost = 0.0
        day_calories = 0

        for slot_idx, slot in enumerate(active_slots):
            slot_pool = [item for item in eligible if str(item[2].meal_type).lower() == slot]
            candidate_pool = slot_pool if slot_pool else eligible

            non_repeating = [
                item for item in candidate_pool
                if not used_recipe_history or item[2].code != used_recipe_history[-1]
            ]
            chosen_pool = non_repeating if non_repeating else candidate_pool
            _, _, chosen_recipe, scale = chosen_pool[(day_idx + slot_idx) % len(chosen_pool)]
            used_recipe_history.append(chosen_recipe.code)

            meal_buy_cost = 0.0
            for ing in (chosen_recipe.ingredients or []):
                code = str(ing.get("product_code", "")).strip()
                needed = round(float(ing.get("amount", 0.0)) * scale, 4)
                avail = float(running_pantry.get(code, 0.0))

                if avail >= needed:
                    running_pantry[code] = round(avail - needed, 4)
                else:
                    deficit = round(max(0.0, needed - avail), 3)
                    running_pantry[code] = 0.0
                    prod = products_by_code.get(code)
                    if prod and deficit > 0:
                        cost = round(deficit * float(prod.price_kzt), 2)
                        meal_buy_cost = round(meal_buy_cost + cost, 2)
                        if code not in missing_totals:
                            missing_totals[code] = {
                                "product_code": code,
                                "name": prod.name,
                                "unit": prod.unit,
                                "quantity": 0.0,
                                "estimated_cost_kzt": 0.0,
                            }
                        missing_totals[code]["quantity"] = round(missing_totals[code]["quantity"] + deficit, 3)
                        missing_totals[code]["estimated_cost_kzt"] = round(
                            missing_totals[code]["estimated_cost_kzt"] + cost, 2
                        )

            total_shopping_cost = round(total_shopping_cost + meal_buy_cost, 2)
            day_cost = round(day_cost + meal_buy_cost, 2)
            scaled_calories = int(round(chosen_recipe.calories * scale))
            day_calories += scaled_calories

            day_meals.append(
                {
                    "slot": slot,
                    "recipe_id": chosen_recipe.id,
                    "recipe_code": chosen_recipe.code,
                    "recipe_name": chosen_recipe.name,
                    "calories": scaled_calories,
                    "prep_time_min": chosen_recipe.prep_time_min,
                    "additional_cost_kzt": meal_buy_cost,
                }
            )

        days_plan.append(
            {
                "day": day_idx,
                "day_cost_kzt": day_cost,
                "day_calories": day_calories,
                "meals": day_meals,
            }
        )

    within_budget = total_shopping_cost <= float(weekly_budget_kzt)
    warning_message = ""
    if not within_budget:
        diff = round(total_shopping_cost - float(weekly_budget_kzt), 2)
        warning_message = f"Generated plan exceeds weekly budget by {diff} KZT."

    total_init_qty = sum(initial_pantry.values())
    total_rem_qty = sum(running_pantry.get(k, 0.0) for k in initial_pantry)
    usage_ratio = round((total_init_qty - total_rem_qty) / total_init_qty, 3) if total_init_qty > 0 else 0.0

    return GenerationResult(
        total_cost_kzt=total_shopping_cost,
        within_budget=within_budget,
        warning_message=warning_message,
        days_plan=days_plan,
        shopping_list=list(missing_totals.values()),
        pantry_usage_ratio=usage_ratio,
        matched_recipes_count=len(eligible),
    )