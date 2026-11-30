from typing import List, Optional, Any
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=6)
    household_size: int = Field(default=2, ge=1, le=20)
    meals_per_day: int = Field(default=3, ge=1, le=6)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserProfileOut(BaseModel):
    id: int
    full_name: str
    email: str
    household_size: int
    meals_per_day: int

    class Config:
        from_attributes = True


class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    household_size: Optional[int] = Field(default=None, ge=1, le=20)
    meals_per_day: Optional[int] = Field(default=None, ge=1, le=6)


class ProductOut(BaseModel):
    id: int
    code: str
    name: str
    category: str
    unit: str
    price_kzt: float
    notes: str

    class Config:
        from_attributes = True


class PantryItemCreate(BaseModel):
    product_id: int
    quantity: float = Field(..., gt=0)


class PantryItemUpdate(BaseModel):
    quantity: float = Field(..., gt=0)


class PantryItemOut(BaseModel):
    id: int
    product_id: int
    quantity: float
    product: ProductOut

    class Config:
        from_attributes = True


class PreferenceUpdate(BaseModel):
    dietary_tags: List[str] = []
    allergies: List[str] = []
    preferred_cuisines: List[str] = []


class PreferenceOut(BaseModel):
    dietary_tags: List[str]
    allergies: List[str]
    preferred_cuisines: List[str]

    class Config:
        from_attributes = True


class BudgetUpdate(BaseModel):
    weekly_limit_kzt: float = Field(..., gt=0)
    spent_kzt: Optional[float] = Field(default=0.0, ge=0)


class BudgetOut(BaseModel):
    weekly_limit_kzt: float
    spent_kzt: float
    remaining_kzt: float


class RecipeOut(BaseModel):
    id: int
    code: str
    name: str
    meal_type: str
    servings: int
    prep_time_min: int
    calories: int
    estimated_cost_kzt: float
    tags: List[str]
    ingredients: List[Any]
    steps: List[str]

    class Config:
        from_attributes = True


class MealPlanRequest(BaseModel):
    days: int = Field(default=7, ge=1, le=14)


class MealPlanOut(BaseModel):
    id: int
    days: int
    total_cost_kzt: float
    within_budget: bool
    warning_message: str
    plan_data: Any
    shopping_list: List[Any]
    created_at: datetime

    class Config:
        from_attributes = True
