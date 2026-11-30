from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.entities import User, UserPreference, UserBudget
from app.schemas.dto import (
    UserProfileOut,
    UserProfileUpdate,
    PreferenceOut,
    PreferenceUpdate,
    BudgetOut,
    BudgetUpdate,
)

router = APIRouter(prefix="/users", tags=["User Profile, Preferences & Budget"])


@router.get("/me", response_model=UserProfileOut)
def get_profile(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserProfileOut)
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name
    if payload.household_size is not None:
        current_user.household_size = payload.household_size
    if payload.meals_per_day is not None:
        current_user.meals_per_day = payload.meals_per_day
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/preferences", response_model=PreferenceOut)
def get_preferences(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if not pref:
        pref = UserPreference(user_id=current_user.id, dietary_tags=[], allergies=[], preferred_cuisines=[])
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


@router.put("/me/preferences", response_model=PreferenceOut)
def update_preferences(
    payload: PreferenceUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pref = db.query(UserPreference).filter(UserPreference.user_id == current_user.id).first()
    if not pref:
        pref = UserPreference(user_id=current_user.id)
        db.add(pref)
    pref.dietary_tags = payload.dietary_tags
    pref.allergies = payload.allergies
    pref.preferred_cuisines = payload.preferred_cuisines
    db.commit()
    db.refresh(pref)
    return pref


@router.get("/me/budget", response_model=BudgetOut)
def get_budget(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    budget = db.query(UserBudget).filter(UserBudget.user_id == current_user.id).first()
    if not budget:
        budget = UserBudget(user_id=current_user.id, weekly_limit_kzt=50000.0, spent_kzt=0.0)
        db.add(budget)
        db.commit()
        db.refresh(budget)
    return BudgetOut(
        weekly_limit_kzt=budget.weekly_limit_kzt,
        spent_kzt=budget.spent_kzt,
        remaining_kzt=round(budget.weekly_limit_kzt - budget.spent_kzt, 2),
    )


@router.put("/me/budget", response_model=BudgetOut)
def update_budget(
    payload: BudgetUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    budget = db.query(UserBudget).filter(UserBudget.user_id == current_user.id).first()
    if not budget:
        budget = UserBudget(user_id=current_user.id)
        db.add(budget)
    budget.weekly_limit_kzt = payload.weekly_limit_kzt
    if payload.spent_kzt is not None:
        budget.spent_kzt = payload.spent_kzt
    db.commit()
    db.refresh(budget)
    return BudgetOut(
        weekly_limit_kzt=budget.weekly_limit_kzt,
        spent_kzt=budget.spent_kzt,
        remaining_kzt=round(budget.weekly_limit_kzt - budget.spent_kzt, 2),
    )
