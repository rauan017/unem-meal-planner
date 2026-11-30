from typing import List, Dict, Any
from app.models.entities import Recipe, Product


def generate_meal_plan_for_user(
    recipes: List[Recipe],
    products_by_code: Dict[str, Product],
    pantry_by_code: Dict[str, float],
    dietary_tags: List[str],
    allergies: List[str],
    weekly_budget_kzt: float,
    days: int = 7,
    meals_per_day: int = 3,
) -> Dict[str, Any]:
    allergy_lower = [a.strip().lower() for a in allergies if a.strip()]
    diet_lower = [d.strip().lower() for d in dietary_tags if d.strip()]

    eligible_recipes = []
    for r in recipes:
        ing_names = [i["name"].lower() for i in r.ingredients]
        if any(a in name for a in allergy_lower for name in ing_names):
            continue
        if "vegetarian" in diet_lower and "vegetarian" not in [t.lower() for t in r.tags]:
            continue

        matched_count = 0
        out_of_pocket_cost = 0.0
        for ing in r.ingredients:
            code = ing["product_code"]
            needed = float(ing["amount"])
            in_pantry = pantry_by_code.get(code, 0.0)
            if in_pantry >= needed:
                matched_count += 1
            else:
                missing_qty = needed - in_pantry
                prod = products_by_code.get(code)
                if prod:
                    out_of_pocket_cost += missing_qty * prod.price_kzt

        match_ratio = matched_count / max(len(r.ingredients), 1)
        score = match_ratio * 100.0 - (out_of_pocket_cost / 100.0)
        eligible_recipes.append((score, out_of_pocket_cost, r))

    eligible_recipes.sort(key=lambda x: x[0], reverse=True)

    if not eligible_recipes:
        return {
            "total_cost_kzt": 0.0,
            "within_budget": True,
            "warning_message": "No recipes matched all dietary and allergy restrictions.",
            "days_plan": [],
            "shopping_list": [],
        }

    meal_slots = ["breakfast", "lunch", "dinner"][:meals_per_day]
    days_plan = []
    running_pantry = dict(pantry_by_code)
    missing_totals: Dict[str, Dict[str, Any]] = {}
    total_shopping_cost = 0.0

    for day_idx in range(1, days + 1):
        day_meals = []
        day_cost = 0.0
        day_calories = 0

        for slot_idx, slot in enumerate(meal_slots):
            slot_candidates = [item for item in eligible_recipes if item[2].meal_type == slot]
            pool = slot_candidates if slot_candidates else eligible_recipes
            chosen = pool[(day_idx + slot_idx) % len(pool)][2]

            meal_buy_cost = 0.0
            for ing in chosen.ingredients:
                code = ing["product_code"]
                needed = float(ing["amount"])
                avail = running_pantry.get(code, 0.0)
                if avail >= needed:
                    running_pantry[code] = round(avail - needed, 4)
                else:
                    deficit = round(needed - avail, 4)
                    running_pantry[code] = 0.0
                    prod = products_by_code.get(code)
                    if prod:
                        cost = round(deficit * prod.price_kzt, 2)
                        meal_buy_cost += cost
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
            day_calories += chosen.calories

            day_meals.append(
                {
                    "slot": slot,
                    "recipe_id": chosen.id,
                    "recipe_code": chosen.code,
                    "recipe_name": chosen.name,
                    "calories": chosen.calories,
                    "prep_time_min": chosen.prep_time_min,
                    "additional_cost_kzt": round(meal_buy_cost, 2),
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

    within_budget = total_shopping_cost <= weekly_budget_kzt
    warning = ""
    if not within_budget:
        diff = round(total_shopping_cost - weekly_budget_kzt, 2)
        warning = f"Generated plan exceeds weekly budget by {diff} KZT."

    return {
        "total_cost_kzt": total_shopping_cost,
        "within_budget": within_budget,
        "warning_message": warning,
        "days_plan": days_plan,
        "shopping_list": list(missing_totals.values()),
    }
