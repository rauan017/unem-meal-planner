from sqlalchemy.orm import Session
from app.models.entities import Product, Recipe, User, UserPreference, UserBudget, UserProduct
from app.core.security import get_password_hash


INITIAL_PRODUCTS = [
    {"code": "P01", "name": "Chicken breast", "category": "Meat", "unit": "kg", "price_kzt": 2500.0, "notes": "Common protein"},
    {"code": "P02", "name": "Beef", "category": "Meat", "unit": "kg", "price_kzt": 3500.0, "notes": ""},
    {"code": "P03", "name": "Eggs", "category": "Dairy / Eggs", "unit": "pcs", "price_kzt": 80.0, "notes": ""},
    {"code": "P04", "name": "Milk", "category": "Dairy", "unit": "l", "price_kzt": 450.0, "notes": ""},
    {"code": "P05", "name": "Rice", "category": "Grains", "unit": "kg", "price_kzt": 600.0, "notes": ""},
    {"code": "P06", "name": "Pasta", "category": "Grains", "unit": "kg", "price_kzt": 500.0, "notes": ""},
    {"code": "P07", "name": "Potatoes", "category": "Vegetables", "unit": "kg", "price_kzt": 250.0, "notes": ""},
    {"code": "P08", "name": "Onion", "category": "Vegetables", "unit": "kg", "price_kzt": 200.0, "notes": ""},
    {"code": "P09", "name": "Carrot", "category": "Vegetables", "unit": "kg", "price_kzt": 180.0, "notes": ""},
    {"code": "P10", "name": "Tomato", "category": "Vegetables", "unit": "kg", "price_kzt": 700.0, "notes": ""},
    {"code": "P11", "name": "Cucumber", "category": "Vegetables", "unit": "kg", "price_kzt": 500.0, "notes": ""},
    {"code": "P12", "name": "Apple", "category": "Fruits", "unit": "kg", "price_kzt": 600.0, "notes": ""},
    {"code": "P13", "name": "Banana", "category": "Fruits", "unit": "kg", "price_kzt": 800.0, "notes": ""},
    {"code": "P14", "name": "Bread", "category": "Bakery", "unit": "pcs", "price_kzt": 200.0, "notes": ""},
    {"code": "P15", "name": "Butter", "category": "Dairy", "unit": "kg", "price_kzt": 3500.0, "notes": ""},
    {"code": "P16", "name": "Oil (sunflower)", "category": "Pantry", "unit": "l", "price_kzt": 900.0, "notes": ""},
    {"code": "P17", "name": "Salt", "category": "Pantry", "unit": "kg", "price_kzt": 150.0, "notes": ""},
    {"code": "P18", "name": "Sugar", "category": "Pantry", "unit": "kg", "price_kzt": 400.0, "notes": ""},
    {"code": "P19", "name": "Black pepper", "category": "Spices", "unit": "g", "price_kzt": 50.0, "notes": ""},
    {"code": "P20", "name": "Garlic", "category": "Vegetables", "unit": "kg", "price_kzt": 1200.0, "notes": ""},
]

INITIAL_RECIPES = [
    {
        "code": "R01",
        "name": "Chicken Rice Bowl",
        "meal_type": "lunch",
        "servings": 2,
        "prep_time_min": 35,
        "calories": 520,
        "estimated_cost_kzt": 1200.0,
        "tags": ["high-protein", "quick", "halal"],
        "ingredients": [
            {"product_code": "P01", "name": "Chicken breast", "amount": 0.3, "unit": "kg"},
            {"product_code": "P05", "name": "Rice", "amount": 0.2, "unit": "kg"},
            {"product_code": "P09", "name": "Carrot", "amount": 0.1, "unit": "kg"},
            {"product_code": "P08", "name": "Onion", "amount": 0.05, "unit": "kg"},
            {"product_code": "P16", "name": "Oil (sunflower)", "amount": 0.02, "unit": "l"},
        ],
        "steps": [
            "Cook rice until tender.",
            "Dice chicken breast, onion, and carrot; fry in sunflower oil until golden.",
            "Combine rice with chicken and vegetables, season with salt and pepper.",
        ],
    },
    {
        "code": "R02",
        "name": "Pasta with Tomato and Garlic",
        "meal_type": "lunch",
        "servings": 2,
        "prep_time_min": 25,
        "calories": 440,
        "estimated_cost_kzt": 700.0,
        "tags": ["vegetarian", "quick", "halal"],
        "ingredients": [
            {"product_code": "P06", "name": "Pasta", "amount": 0.2, "unit": "kg"},
            {"product_code": "P10", "name": "Tomato", "amount": 0.3, "unit": "kg"},
            {"product_code": "P20", "name": "Garlic", "amount": 0.02, "unit": "kg"},
            {"product_code": "P16", "name": "Oil (sunflower)", "amount": 0.02, "unit": "l"},
        ],
        "steps": [
            "Boil pasta in salted water until al dente.",
            "Saute minced garlic and diced tomatoes in sunflower oil for 5 minutes.",
            "Toss pasta with the warm tomato-garlic sauce.",
        ],
    },
    {
        "code": "R03",
        "name": "Potato and Egg Breakfast",
        "meal_type": "breakfast",
        "servings": 2,
        "prep_time_min": 20,
        "calories": 420,
        "estimated_cost_kzt": 400.0,
        "tags": ["breakfast", "budget", "vegetarian", "halal"],
        "ingredients": [
            {"product_code": "P07", "name": "Potatoes", "amount": 0.4, "unit": "kg"},
            {"product_code": "P03", "name": "Eggs", "amount": 3.0, "unit": "pcs"},
            {"product_code": "P08", "name": "Onion", "amount": 0.05, "unit": "kg"},
            {"product_code": "P16", "name": "Oil (sunflower)", "amount": 0.02, "unit": "l"},
        ],
        "steps": [
            "Slice potatoes and onion thinly and fry in oil until crispy.",
            "Crack eggs over the potatoes, cover, and cook until set.",
        ],
    },
    {
        "code": "R04",
        "name": "Beef Stew",
        "meal_type": "dinner",
        "servings": 3,
        "prep_time_min": 50,
        "calories": 610,
        "estimated_cost_kzt": 1800.0,
        "tags": ["dinner", "hearty", "high-protein", "halal"],
        "ingredients": [
            {"product_code": "P02", "name": "Beef", "amount": 0.4, "unit": "kg"},
            {"product_code": "P07", "name": "Potatoes", "amount": 0.3, "unit": "kg"},
            {"product_code": "P09", "name": "Carrot", "amount": 0.15, "unit": "kg"},
            {"product_code": "P08", "name": "Onion", "amount": 0.1, "unit": "kg"},
            {"product_code": "P16", "name": "Oil (sunflower)", "amount": 0.02, "unit": "l"},
        ],
        "steps": [
            "Cut beef into cubes and brown in oil.",
            "Add chopped potatoes, carrots, onion, and water; simmer for 35 minutes.",
        ],
    },
    {
        "code": "R05",
        "name": "Vegetable Omelette",
        "meal_type": "breakfast",
        "servings": 2,
        "prep_time_min": 15,
        "calories": 380,
        "estimated_cost_kzt": 500.0,
        "tags": ["vegetarian", "breakfast", "quick", "halal"],
        "ingredients": [
            {"product_code": "P03", "name": "Eggs", "amount": 4.0, "unit": "pcs"},
            {"product_code": "P10", "name": "Tomato", "amount": 0.15, "unit": "kg"},
            {"product_code": "P08", "name": "Onion", "amount": 0.05, "unit": "kg"},
            {"product_code": "P16", "name": "Oil (sunflower)", "amount": 0.015, "unit": "l"},
        ],
        "steps": [
            "Saute chopped tomatoes and onion briefly.",
            "Pour beaten eggs over vegetables and cook on low heat for 5 minutes.",
        ],
    },
]


def seed_initial_data(db: Session) -> None:
    if db.query(Product).count() == 0:
        for item in INITIAL_PRODUCTS:
            db.add(Product(**item))
        db.commit()

    if db.query(Recipe).count() == 0:
        for rec in INITIAL_RECIPES:
            db.add(Recipe(**rec))
        db.commit()

    demo_email = "aigerim@mail.kz"
    if not db.query(User).filter(User.email == demo_email).first():
        demo_user = User(
            full_name="Aigerim K.",
            email=demo_email,
            hashed_password=get_password_hash("unem2026"),
            household_size=3,
            meals_per_day=3,
        )
        db.add(demo_user)
        db.commit()
        db.refresh(demo_user)

        db.add(
            UserPreference(
                user_id=demo_user.id,
                dietary_tags=["Halal", "High protein"],
                allergies=["Peanuts"],
                preferred_cuisines=["Kazakh", "Italian"],
            )
        )
        db.add(UserBudget(user_id=demo_user.id, weekly_limit_kzt=50000.0, spent_kzt=0.0))

        starter_pantry = [
            ("P01", 1.2),
            ("P03", 10.0),
            ("P05", 2.0),
            ("P07", 3.0),
            ("P08", 1.0),
            ("P04", 1.0),
        ]
        for code, qty in starter_pantry:
            prod = db.query(Product).filter(Product.code == code).first()
            if prod:
                db.add(UserProduct(user_id=demo_user.id, product_id=prod.id, quantity=qty))
        db.commit()
