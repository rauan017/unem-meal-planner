export interface ProductCatalogItem {
  id: number;
  code: string;
  name: string;
  category: string;
  unit: string;
  price_kzt: number;
  notes: string;
}

export interface PantryItem {
  id: number;
  product_id: number;
  quantity: number;
  product: ProductCatalogItem;
}

export interface UserPreferences {
  dietary_tags: string[];
  allergies: string[];
  preferred_cuisines: string[];
}

export interface UserBudget {
  weekly_limit_kzt: number;
  spent_kzt: number;
  remaining_kzt: number;
}

export interface MealSlotItem {
  slot: string;
  recipe_id: number;
  recipe_code: string;
  recipe_name: string;
  calories: number;
  prep_time_min: number;
  additional_cost_kzt: number;
}

export interface DayPlanItem {
  day: number;
  day_cost_kzt: number;
  day_calories: number;
  meals: MealSlotItem[];
}

export interface ShoppingListItem {
  product_code: string;
  name: string;
  unit: string;
  quantity: number;
  estimated_cost_kzt: number;
}

export interface MealPlanResponse {
  id: number;
  days: number;
  total_cost_kzt: number;
  within_budget: boolean;
  warning_message: string;
  plan_data: DayPlanItem[];
  shopping_list: ShoppingListItem[];
  created_at: string;
}

export interface RecipeItem {
  id: number;
  code: string;
  name: string;
  meal_type: string;
  servings: number;
  prep_time_min: number;
  calories: number;
  estimated_cost_kzt: number;
  tags: string[];
  ingredients: { product_code: string; name: string; amount: number; unit: string }[];
  steps: string[];
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000/api/v1";

export async function loginUser(email: string, password: string): Promise<string> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    throw new Error("Ошибка входа. Проверьте email и пароль.");
  }
  const data = await res.json();
  return data.access_token as string;
}

async function authFetch<T>(path: string, token: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
      ...(init?.headers || {}),
    },
  });
  if (!res.ok) {
    const errText = await res.text();
    throw new Error(errText || `Request failed (${res.status})`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

export const unemApi = {
  getProducts: (token: string) => authFetch<ProductCatalogItem[]>("/products", token),
  getPantry: (token: string) => authFetch<PantryItem[]>("/pantry", token),
  addPantryItem: (token: string, product_id: number, quantity: number) =>
    authFetch<PantryItem>("/pantry", token, {
      method: "POST",
      body: JSON.stringify({ product_id, quantity }),
    }),
  deletePantryItem: (token: string, item_id: number) =>
    authFetch<void>(`/pantry/${item_id}`, token, {
      method: "DELETE",
    }),
  getPreferences: (token: string) => authFetch<UserPreferences>("/users/me/preferences", token),
  updatePreferences: (token: string, payload: UserPreferences) =>
    authFetch<UserPreferences>("/users/me/preferences", token, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  getBudget: (token: string) => authFetch<UserBudget>("/users/me/budget", token),
  updateBudget: (token: string, weekly_limit_kzt: number, spent_kzt = 0) =>
    authFetch<UserBudget>("/users/me/budget", token, {
      method: "PUT",
      body: JSON.stringify({ weekly_limit_kzt, spent_kzt }),
    }),
  getRecipes: (token: string) => authFetch<RecipeItem[]>("/recipes", token),
  getMealPlans: (token: string) => authFetch<MealPlanResponse[]>("/meal-plans", token),
  generateMealPlan: (token: string, days: number) =>
    authFetch<MealPlanResponse>("/meal-plans/generate", token, {
      method: "POST",
      body: JSON.stringify({ days }),
    }),
};
