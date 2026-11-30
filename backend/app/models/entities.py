from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text, JSON
from sqlalchemy.orm import relationship
from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    household_size = Column(Integer, default=2)
    meals_per_day = Column(Integer, default=3)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    pantry_items = relationship("UserProduct", back_populates="user", cascade="all, delete-orphan")
    preference = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    budget = relationship("UserBudget", back_populates="user", uselist=False, cascade="all, delete-orphan")
    meal_plans = relationship("MealPlan", back_populates="user", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)
    name = Column(String(100), unique=True, nullable=False)
    category = Column(String(50), nullable=False)
    unit = Column(String(20), nullable=False)
    price_kzt = Column(Float, nullable=False)
    notes = Column(String(255), default="")


class UserProduct(Base):
    __tablename__ = "user_products"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    quantity = Column(Float, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="pantry_items")
    product = relationship("Product")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    dietary_tags = Column(JSON, default=list)
    allergies = Column(JSON, default=list)
    preferred_cuisines = Column(JSON, default=list)

    user = relationship("User", back_populates="preference")


class UserBudget(Base):
    __tablename__ = "user_budgets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    weekly_limit_kzt = Column(Float, default=50000.0)
    spent_kzt = Column(Float, default=0.0)

    user = relationship("User", back_populates="budget")


class Recipe(Base):
    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(20), unique=True, index=True, nullable=False)
    name = Column(String(150), nullable=False)
    meal_type = Column(String(30), default="lunch")
    servings = Column(Integer, default=2)
    prep_time_min = Column(Integer, default=30)
    calories = Column(Integer, default=500)
    estimated_cost_kzt = Column(Float, nullable=False)
    tags = Column(JSON, default=list)
    ingredients = Column(JSON, default=list)
    steps = Column(JSON, default=list)


class MealPlan(Base):
    __tablename__ = "meal_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    days = Column(Integer, default=7)
    total_cost_kzt = Column(Float, nullable=False)
    within_budget = Column(Integer, default=1)
    warning_message = Column(Text, default="")
    plan_data = Column(JSON, default=dict)
    shopping_list = Column(JSON, default=list)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", back_populates="meal_plans")
