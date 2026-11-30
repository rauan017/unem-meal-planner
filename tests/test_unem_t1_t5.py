import sys
from pathlib import Path
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.database import Base, get_db
from app.main import app
from app.services.seed_data import seed_initial_data
from app.services.recipe_engine import generate_meal_plan_engine
from app.models.entities import Product, Recipe


TEST_DB_URL = "sqlite:///./test_unem_t1_t5.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="function")
def client():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()

    def override_get_db():
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def _auth_headers(client: TestClient) -> dict:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "aigerim@mail.kz", "password": "unem2026"},
    )
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_t1_manage_available_products(client: TestClient):
    headers = _auth_headers(client)

    initial_pantry = client.get("/api/v1/pantry", headers=headers)
    assert initial_pantry.status_code == 200
    initial_count = len(initial_pantry.json())

    products = client.get("/api/v1/products", headers=headers).json()
    tomato = next(p for p in products if p["code"] == "P10")

    add_resp = client.post(
        "/api/v1/pantry",
        headers=headers,
        json={"product_id": tomato["id"], "quantity": 2.5},
    )
    assert add_resp.status_code == 201
    created_item = add_resp.json()
    assert created_item["quantity"] == 2.5

    after_add = client.get("/api/v1/pantry", headers=headers).json()
    assert len(after_add) == initial_count + 1

    del_resp = client.delete(f"/api/v1/pantry/{created_item['id']}", headers=headers)
    assert del_resp.status_code == 204

    after_del = client.get("/api/v1/pantry", headers=headers).json()
    assert len(after_del) == initial_count


def test_t2_set_preferences_and_budget(client: TestClient):
    headers = _auth_headers(client)

    pref_resp = client.put(
        "/api/v1/users/me/preferences",
        headers=headers,
        json={
            "dietary_tags": ["Vegetarian", "Halal"],
            "allergies": ["Eggs"],
            "preferred_cuisines": ["Italian"],
        },
    )
    assert pref_resp.status_code == 200
    pref_data = pref_resp.json()
    assert "Vegetarian" in pref_data["dietary_tags"]
    assert "Eggs" in pref_data["allergies"]

    budget_resp = client.put(
        "/api/v1/users/me/budget",
        headers=headers,
        json={"weekly_limit_kzt": 15000.0, "spent_kzt": 0.0},
    )
    assert budget_resp.status_code == 200
    assert budget_resp.json()["weekly_limit_kzt"] == 15000.0


def test_t3_generate_meal_plan(client: TestClient):
    headers = _auth_headers(client)

    gen_resp = client.post(
        "/api/v1/meal-plans/generate",
        headers=headers,
        json={"days": 3},
    )
    assert gen_resp.status_code == 201
    plan = gen_resp.json()
    assert plan["days"] == 3
    assert len(plan["plan_data"]) == 3
    for day in plan["plan_data"]:
        assert len(day["meals"]) >= 1
        assert day["day_calories"] > 0


def test_t4_view_meal_plan_and_recipes(client: TestClient):
    headers = _auth_headers(client)

    recipes_resp = client.get("/api/v1/recipes", headers=headers)
    assert recipes_resp.status_code == 200
    recipes = recipes_resp.json()
    assert len(recipes) >= 5
    first_recipe = recipes[0]
    assert "ingredients" in first_recipe and len(first_recipe["ingredients"]) > 0
    assert "steps" in first_recipe and len(first_recipe["steps"]) > 0

    client.post("/api/v1/meal-plans/generate", headers=headers, json={"days": 3})
    plans_resp = client.get("/api/v1/meal-plans", headers=headers)
    assert plans_resp.status_code == 200
    plans = plans_resp.json()
    assert len(plans) >= 1
    assert "shopping_list" in plans[0]


def test_t5_constraint_satisfaction_and_budget_warning():
    db = TestingSessionLocal()
    try:
        seed_initial_data(db)
        products_by_code = {p.code: p for p in db.query(Product).all()}
        recipes = db.query(Recipe).all()
    finally:
        db.close()

    low_budget_res = generate_meal_plan_engine(
        recipes=recipes,
        products_by_code=products_by_code,
        pantry_by_code={},
        dietary_tags=["Halal"],
        allergies=[],
        weekly_budget_kzt=100.0,
        days=3,
        meals_per_day=3,
        household_size=1,
    )
    assert low_budget_res.within_budget is False
    assert "exceeds weekly budget" in low_budget_res.warning_message.lower()
    assert len(low_budget_res.days_plan) == 3

    veg_res = generate_meal_plan_engine(
        recipes=recipes,
        products_by_code=products_by_code,
        pantry_by_code={"P06": 1.0, "P10": 1.0, "P20": 0.1, "P16": 0.2},
        dietary_tags=["Vegetarian"],
        allergies=["Eggs"],
        weekly_budget_kzt=50000.0,
        days=2,
        meals_per_day=2,
        household_size=1,
    )
    chosen_names = [
        meal["recipe_name"]
        for day in veg_res.days_plan
        for meal in day["meals"]
    ]
    assert "Potato and Egg Breakfast" not in chosen_names
    assert "Vegetable Omelette" not in chosen_names
    assert "Beef Stew" not in chosen_names
    assert len(chosen_names) > 0