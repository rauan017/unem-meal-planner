from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.entities import User, Product, UserProduct, UserPreference, UserBudget, Recipe, MealPlan
from app.schemas.dto import RecipeOut, MealPlanRequest, MealPlanOut
from app.services.recipe_engine_adapter import generate_meal_plan_for_user

router = APIRouter(tags=["Recipes & Meal Plans"])


@router.get("/recipes", response_model=List[RecipeOut])
def list_recipes(db: Session = Depends(get_db)):
    return db.query(Recipe).order_by(Recipe.code).all()


@router.get("/recipes/{recipe_id}", response_model=RecipeOut)
def get_recipe_details(recipe_id: int, db: Session = Depends(get_db)):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if not recipe:
        raise HTTPException(status_code=404, detail="Recipe not found")
    return recipe


@router.post("/meal-plans/generate", response_model=MealPlanOut, status_code=status.HTTP_201_CREATED)
def generate_plan(
    payload: MealPlanRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    products = db.query(Product).all()
    products_by_code = {p.code: p for p in products}

    pantry_items = db.query(UserProduct).filter(UserProduct.user_id == current_user.id).all()
    pantry_by_code = {item.product.code: item.quantity for item in pantry_items if item.product}

    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    dietary_tags = pref.dietary_tags if pref else []
    allergies = pref.allergies if pref else []

    budget = db.query(UserBudget).filter(UserBudget.user_id == current_user.id).first()
    weekly_limit = budget.weekly_limit_kzt if budget else 50000.0

    recipes = db.query(Recipe).all()

    result = generate_meal_plan_for_user(
        recipes=recipes,
        products_by_code=products_by_code,
        pantry_by_code=pantry_by_code,
        dietary_tags=dietary_tags,
        allergies=allergies,
        weekly_budget_kzt=weekly_limit,
        days=payload.days,
        meals_per_day=current_user.meals_per_day,
        household_size=current_user.household_size,
    )

    plan = MealPlan(
        user_id=current_user.id,
        days=payload.days,
        total_cost_kzt=result["total_cost_kzt"],
        within_budget=1 if result["within_budget"] else 0,
        warning_message=result["warning_message"],
        plan_data=result["days_plan"],
        shopping_list=result["shopping_list"],
    )
    db.add(plan)
    if budget:
        budget.spent_kzt = result["total_cost_kzt"]
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/meal-plans", response_model=List[MealPlanOut])
def get_user_meal_plans(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(MealPlan)
        .filter(MealPlan.user_id == current_user.id)
        .order_by(MealPlan.created_at.desc())
        .all()
    )