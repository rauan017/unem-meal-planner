"use client";

import React, { useEffect, useState, useCallback } from "react";
import {
  loginUser,
  unemApi,
  ProductCatalogItem,
  PantryItem,
  UserPreferences,
  UserBudget,
  MealPlanResponse,
  RecipeItem,
} from "@/lib/api";

type TabKey = "plan" | "pantry" | "recipes" | "settings";

const DIET_OPTIONS = ["Halal", "High protein", "Vegetarian", "Low carb"];
const ALLERGY_OPTIONS = ["Peanuts", "Shellfish", "Lactose", "Eggs"];
const CUISINE_OPTIONS = ["Kazakh", "Italian", "Asian", "Turkish"];

export default function UnemDashboardPage() {
  const [token, setToken] = useState<string>("");
  const [email, setEmail] = useState<string>("aigerim@mail.kz");
  const [password, setPassword] = useState<string>("unem2026");
  const [authError, setAuthError] = useState<string>("");

  const [activeTab, setActiveTab] = useState<TabKey>("plan");
  const [loading, setLoading] = useState<boolean>(false);
  const [generating, setGenerating] = useState<boolean>(false);
  const [statusMessage, setStatusMessage] = useState<string>("");

  const [catalog, setCatalog] = useState<ProductCatalogItem[]>([]);
  const [pantry, setPantry] = useState<PantryItem[]>([]);
  const [selectedProductId, setSelectedProductId] = useState<number>(1);
  const [quantityInput, setQuantityInput] = useState<string>("1");

  const [preferences, setPreferences] = useState<UserPreferences>({
    dietary_tags: [],
    allergies: [],
    preferred_cuisines: [],
  });
  const [budget, setBudget] = useState<UserBudget>({
    weekly_limit_kzt: 50000,
    spent_kzt: 0,
    remaining_kzt: 50000,
  });
  const [budgetInput, setBudgetInput] = useState<string>("50000");

  const [daysInput, setDaysInput] = useState<number>(7);
  const [plans, setPlans] = useState<MealPlanResponse[]>([]);
  const [recipes, setRecipes] = useState<RecipeItem[]>([]);

  const loadWorkspaceData = useCallback(async (jwt: string) => {
    setLoading(true);
    setStatusMessage("");
    try {
      const [prods, pantryItems, prefs, budgetData, planList, recipeList] = await Promise.all([
        unemApi.getProducts(jwt),
        unemApi.getPantry(jwt),
        unemApi.getPreferences(jwt),
        unemApi.getBudget(jwt),
        unemApi.getMealPlans(jwt),
        unemApi.getRecipes(jwt),
      ]);
      setCatalog(prods);
      if (prods.length > 0) setSelectedProductId(prods[0].id);
      setPantry(pantryItems);
      setPreferences(prefs);
      setBudget(budgetData);
      setBudgetInput(String(budgetData.weekly_limit_kzt));
      setPlans(planList);
      setRecipes(recipeList);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Ошибка загрузки данных");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const saved = typeof window !== "undefined" ? localStorage.getItem("unem_token") : null;
    if (saved) {
      setToken(saved);
      loadWorkspaceData(saved);
    }
  }, [loadWorkspaceData]);

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setAuthError("");
    setLoading(true);
    try {
      const jwt = await loginUser(email, password);
      localStorage.setItem("unem_token", jwt);
      setToken(jwt);
      await loadWorkspaceData(jwt);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Не удалось войти");
      setLoading(false);
    }
  }

  function handleLogout() {
    localStorage.removeItem("unem_token");
    setToken("");
    setPlans([]);
  }

  async function handleAddPantry(e: React.FormEvent) {
    e.preventDefault();
    if (!token) return;
    const qty = parseFloat(quantityInput);
    if (isNaN(qty) || qty <= 0) return;
    try {
      await unemApi.addPantryItem(token, selectedProductId, qty);
      const updated = await unemApi.getPantry(token);
      setPantry(updated);
      setStatusMessage("Продукт добавлен в список наличия");
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Ошибка добавления продукта");
    }
  }

  async function handleDeletePantry(itemId: number) {
    if (!token) return;
    try {
      await unemApi.deletePantryItem(token, itemId);
      setPantry((prev) => prev.filter((item) => item.id !== itemId));
      setStatusMessage("Продукт удалён");
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Ошибка удаления");
    }
  }

  function toggleArrayItem(list: string[], value: string): string[] {
    return list.includes(value) ? list.filter((x) => x !== value) : [...list, value];
  }

  async function handleSaveSettings() {
    if (!token) return;
    const parsedBudget = parseFloat(budgetInput);
    if (isNaN(parsedBudget) || parsedBudget <= 0) return;
    try {
      const [updatedPrefs, updatedBudget] = await Promise.all([
        unemApi.updatePreferences(token, preferences),
        unemApi.updateBudget(token, parsedBudget, budget.spent_kzt),
      ]);
      setPreferences(updatedPrefs);
      setBudget(updatedBudget);
      setStatusMessage("Предпочтения и бюджет сохранены");
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Ошибка сохранения настроек");
    }
  }

  async function handleGeneratePlan() {
    if (!token) return;
    setGenerating(true);
    setStatusMessage("");
    try {
      const created = await unemApi.generateMealPlan(token, daysInput);
      setPlans((prev) => [created, ...prev]);
      const updatedBudget = await unemApi.getBudget(token);
      setBudget(updatedBudget);
      setActiveTab("plan");
      setStatusMessage(`План на ${created.days} дн. сформирован`);
    } catch (err) {
      setStatusMessage(err instanceof Error ? err.message : "Ошибка генерации плана");
    } finally {
      setGenerating(false);
    }
  }

  if (!token) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))",
        }}
      >
        <div
          style={{
            background: "var(--accent-lime)",
            color: "var(--ink-dark)",
            padding: "48px 36px",
            display: "flex",
            flexDirection: "column",
            justifyContent: "space-between",
          }}
        >
          <div className="brand-logo" style={{ color: "var(--ink-dark)", paddingLeft: 0 }}>
            UNEM
          </div>
          <div>
            <h1 className="font-serif-display" style={{ fontSize: "52px", lineHeight: 1.05 }}>
              Eat well. <span className="font-serif-italic">Spend less.</span>
            </h1>
            <p style={{ marginTop: 16, maxWidth: 440, fontSize: 15 }}>
              Персональные планы питания и рецепты на основе продуктов дома, диеты и семейного бюджета в KZT.
            </p>
          </div>
          <div style={{ fontSize: 13, fontWeight: 600 }}>
            20 продуктов в базе · KZT бюджет · Автоподбор рациона
          </div>
        </div>

        <div
          style={{
            background: "#ffffff",
            padding: "48px 36px",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <form onSubmit={handleLogin} style={{ width: "100%", maxWidth: 400 }}>
            <h2 className="font-serif-display" style={{ fontSize: "36px", marginBottom: 8 }}>
              Вход в систему
            </h2>
            <p style={{ color: "var(--ink-muted)", fontSize: 14, marginBottom: 20 }}>
              Демо-аккаунт уже подставлен для быстрой проверки API
            </p>

            <div style={{ marginBottom: 14 }}>
              <label style={{ display: "block", fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
                Email
              </label>
              <input
                type="email"
                className="input-field"
                style={{ width: "100%" }}
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>

            <div style={{ marginBottom: 20 }}>
              <label style={{ display: "block", fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
                Пароль
              </label>
              <input
                type="password"
                className="input-field"
                style={{ width: "100%" }}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
            </div>

            {authError && (
              <div style={{ color: "#b91c1c", fontSize: 13, marginBottom: 14 }}>{authError}</div>
            )}

            <button type="submit" className="btn-dark" style={{ width: "100%" }} disabled={loading}>
              {loading ? "Входим..." : "Войти"}
            </button>
          </form>
        </div>
      </div>
    );
  }

  const latestPlan = plans[0] || null;

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="brand-logo">UNEM</div>
          <button
            type="button"
            className={`nav-btn ${activeTab === "plan" ? "active" : ""}`}
            onClick={() => setActiveTab("plan")}
          >
            План питания
          </button>
          <button
            type="button"
            className={`nav-btn ${activeTab === "pantry" ? "active" : ""}`}
            onClick={() => setActiveTab("pantry")}
          >
            Мои продукты ({pantry.length})
          </button>
          <button
            type="button"
            className={`nav-btn ${activeTab === "recipes" ? "active" : ""}`}
            onClick={() => setActiveTab("recipes")}
          >
            Рецепты ({recipes.length})
          </button>
          <button
            type="button"
            className={`nav-btn ${activeTab === "settings" ? "active" : ""}`}
            onClick={() => setActiveTab("settings")}
          >
            Диета и бюджет
          </button>
        </div>

        <button type="button" className="btn-outline" style={{ color: "#ffffff" }} onClick={handleLogout}>
          Выйти
        </button>
      </aside>

      <main className="main-content">
        <div className="top-bar">
          <div>
            <h1 className="page-title font-serif-display">
              {activeTab === "plan" && (
                <>
                  План <span className="font-serif-italic">питания</span>
                </>
              )}
              {activeTab === "pantry" && (
                <>
                  Мои <span className="font-serif-italic">продукты</span>
                </>
              )}
              {activeTab === "recipes" && (
                <>
                  База <span className="font-serif-italic">рецептов</span>
                </>
              )}
              {activeTab === "settings" && (
                <>
                  Диета и <span className="font-serif-italic">бюджет</span>
                </>
              )}
            </h1>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10, flexWrap: "wrap" }}>
            <select
              className="input-field"
              value={daysInput}
              onChange={(e) => setDaysInput(Number(e.target.value))}
            >
              <option value={3}>3 дня</option>
              <option value={5}>5 дней</option>
              <option value={7}>7 дней</option>
            </select>
            <button type="button" className="btn-lime" onClick={handleGeneratePlan} disabled={generating}>
              {generating ? "Формируем..." : "Сформировать план"}
            </button>
          </div>
        </div>

        {statusMessage && (
          <div className="card" style={{ padding: "12px 18px", background: "var(--bg-soft)" }}>
            <span style={{ fontSize: 14, fontWeight: 600 }}>{statusMessage}</span>
          </div>
        )}

        <div className="kpi-grid">
          <div className="kpi-card-dark">
            <div className="kpi-label">Бюджет на неделю</div>
            <div className="kpi-value font-serif-display">
              {budget.spent_kzt.toLocaleString()} / {budget.weekly_limit_kzt.toLocaleString()} KZT
            </div>
          </div>
          <div className="kpi-card-lime">
            <div className="kpi-label">Продуктов в наличии</div>
            <div className="kpi-value font-serif-display">{pantry.length} позиций</div>
          </div>
          <div className="kpi-card-dark">
            <div className="kpi-label">Докупка по плану</div>
            <div className="kpi-value font-serif-display">
              {latestPlan ? `${latestPlan.total_cost_kzt.toLocaleString()} KZT` : "0 KZT"}
            </div>
          </div>
        </div>

        {activeTab === "plan" && (
          <>
            {!latestPlan ? (
              <div className="card">
                <h2 className="font-serif-display" style={{ fontSize: 28, marginBottom: 8 }}>
                  План ещё не сформирован
                </h2>
                <p style={{ color: "var(--ink-muted)", marginBottom: 16 }}>
                  Нажмите «Сформировать план», чтобы подобрать рацион с учётом продуктов дома, диеты и бюджета.
                </p>
                <button type="button" className="btn-lime" onClick={handleGeneratePlan} disabled={generating}>
                  Сформировать план
                </button>
              </div>
            ) : (
              <>
                {latestPlan.warning_message && (
                  <div
                    className="card"
                    style={{
                      background: "#fef3c7",
                      borderColor: "#f59e0b",
                      marginBottom: 18,
                    }}
                  >
                    <strong>Предупреждение по бюджету:</strong> {latestPlan.warning_message}
                  </div>
                )}

                <div className="days-grid" style={{ marginBottom: 22 }}>
                  {latestPlan.plan_data.map((day) => (
                    <div key={day.day} className="card" style={{ marginBottom: 0 }}>
                      <div
                        style={{
                          display: "flex",
                          justifyContent: "space-between",
                          alignItems: "baseline",
                          marginBottom: 6,
                        }}
                      >
                        <strong style={{ fontSize: 16 }}>День {day.day}</strong>
                        <span style={{ fontSize: 13, color: "var(--ink-muted)" }}>
                          {day.day_calories} ккал
                        </span>
                      </div>
                      <div style={{ fontSize: 13, fontWeight: 600, color: "var(--ink-muted)" }}>
                        Докупка за день: {day.day_cost_kzt.toLocaleString()} KZT
                      </div>

                      {day.meals.map((meal, idx) => (
                        <div key={`${day.day}-${meal.slot}-${idx}`} className="meal-row">
                          <div style={{ fontSize: 11, textTransform: "uppercase", fontWeight: 700, color: "var(--ink-muted)" }}>
                            {meal.slot} · {meal.prep_time_min} мин
                          </div>
                          <div style={{ fontSize: 15, fontWeight: 700 }}>{meal.recipe_name}</div>
                          <div style={{ fontSize: 12, color: "var(--ink-muted)" }}>
                            {meal.calories} ккал · +{meal.additional_cost_kzt.toLocaleString()} KZT
                          </div>
                        </div>
                      ))}
                    </div>
                  ))}
                </div>

                <div className="card">
                  <h2 className="font-serif-display" style={{ fontSize: 28, marginBottom: 10 }}>
                    Список покупок (недостающие ингредиенты)
                  </h2>
                  {latestPlan.shopping_list.length === 0 ? (
                    <p style={{ color: "var(--ink-muted)" }}>
                      Все необходимые продукты уже есть в списке наличия.
                    </p>
                  ) : (
                    <div style={{ display: "grid", gap: 8 }}>
                      {latestPlan.shopping_list.map((item) => (
                        <div
                          key={item.product_code}
                          style={{
                            display: "flex",
                            justifyContent: "space-between",
                            padding: "10px 14px",
                            borderRadius: 12,
                            background: "var(--bg-soft)",
                          }}
                        >
                          <span>
                            <strong>{item.name}</strong> — {item.quantity} {item.unit}
                          </span>
                          <strong>{item.estimated_cost_kzt.toLocaleString()} KZT</strong>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </>
            )}
          </>
        )}

        {activeTab === "pantry" && (
          <>
            <form onSubmit={handleAddPantry} className="card">
              <h2 className="font-serif-display" style={{ fontSize: 28, marginBottom: 12 }}>
                Добавить продукт в наличие
              </h2>
              <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
                <select
                  className="input-field"
                  style={{ minWidth: 220, flex: 1 }}
                  value={selectedProductId}
                  onChange={(e) => setSelectedProductId(Number(e.target.value))}
                >
                  {catalog.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name} ({p.unit} · {p.price_kzt} KZT)
                    </option>
                  ))}
                </select>
                <input
                  type="number"
                  step="0.1"
                  min="0.1"
                  className="input-field"
                  style={{ width: 140 }}
                  value={quantityInput}
                  onChange={(e) => setQuantityInput(e.target.value)}
                  placeholder="Кол-во"
                  required
                />
                <button type="submit" className="btn-lime">
                  Добавить
                </button>
              </div>
            </form>

            <div className="grid-2">
              {pantry.map((item) => (
                <div
                  key={item.id}
                  className="card"
                  style={{
                    marginBottom: 0,
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                  }}
                >
                  <div>
                    <div style={{ fontSize: 16, fontWeight: 700 }}>{item.product.name}</div>
                    <div style={{ fontSize: 13, color: "var(--ink-muted)" }}>
                      {item.product.category} · {item.quantity} {item.product.unit} ·{" "}
                      {item.product.price_kzt} KZT/{item.product.unit}
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn-outline"
                    onClick={() => handleDeletePantry(item.id)}
                  >
                    Удалить
                  </button>
                </div>
              ))}
            </div>
          </>
        )}

        {activeTab === "recipes" && (
          <div className="grid-2">
            {recipes.map((rec) => (
              <div key={rec.id} className="card" style={{ marginBottom: 0 }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
                  <h2 className="font-serif-display" style={{ fontSize: 28 }}>
                    {rec.name}
                  </h2>
                  <strong>~{rec.estimated_cost_kzt.toLocaleString()} KZT</strong>
                </div>
                <div style={{ fontSize: 13, color: "var(--ink-muted)", marginBottom: 8 }}>
                  {rec.meal_type} · {rec.prep_time_min} мин · {rec.calories} ккал · {rec.servings} порц.
                </div>
                <div style={{ marginBottom: 10 }}>
                  {rec.tags.map((tag) => (
                    <span key={tag} className="badge-tag">
                      {tag}
                    </span>
                  ))}
                </div>
                <div style={{ fontSize: 13, marginBottom: 8 }}>
                  <strong>Ингредиенты:</strong>{" "}
                  {rec.ingredients.map((i) => `${i.name} (${i.amount} ${i.unit})`).join(", ")}
                </div>
                <ol style={{ paddingLeft: 18, fontSize: 13, color: "var(--ink-muted)" }}>
                  {rec.steps.map((step, i) => (
                    <li key={i}>{step}</li>
                  ))}
                </ol>
              </div>
            ))}
          </div>
        )}

        {activeTab === "settings" && (
          <div className="grid-2">
            <div className="card" style={{ marginBottom: 0 }}>
              <h2 className="font-serif-display" style={{ fontSize: 28, marginBottom: 12 }}>
                Диетические предпочтения
              </h2>
              <div style={{ marginBottom: 16 }}>
                {DIET_OPTIONS.map((tag) => (
                  <button
                    key={tag}
                    type="button"
                    className={`pill ${preferences.dietary_tags.includes(tag) ? "selected" : ""}`}
                    onClick={() =>
                      setPreferences((prev) => ({
                        ...prev,
                        dietary_tags: toggleArrayItem(prev.dietary_tags, tag),
                      }))
                    }
                  >
                    {tag}
                  </button>
                ))}
              </div>

              <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 10 }}>Аллергии и исключения</h3>
              <div style={{ marginBottom: 16 }}>
                {ALLERGY_OPTIONS.map((al) => (
                  <button
                    key={al}
                    type="button"
                    className={`pill ${preferences.allergies.includes(al) ? "selected" : ""}`}
                    onClick={() =>
                      setPreferences((prev) => ({
                        ...prev,
                        allergies: toggleArrayItem(prev.allergies, al),
                      }))
                    }
                  >
                    {al}
                  </button>
                ))}
              </div>

              <h3 style={{ fontSize: 15, fontWeight: 700, marginBottom: 10 }}>Предпочитаемые кухни</h3>
              <div>
                {CUISINE_OPTIONS.map((c) => (
                  <button
                    key={c}
                    type="button"
                    className={`pill ${preferences.preferred_cuisines.includes(c) ? "selected" : ""}`}
                    onClick={() =>
                      setPreferences((prev) => ({
                        ...prev,
                        preferred_cuisines: toggleArrayItem(prev.preferred_cuisines, c),
                      }))
                    }
                  >
                    {c}
                  </button>
                ))}
              </div>
            </div>

            <div className="card" style={{ marginBottom: 0 }}>
              <h2 className="font-serif-display" style={{ fontSize: 28, marginBottom: 12 }}>
                Недельный бюджет (KZT)
              </h2>
              <p style={{ fontSize: 13, color: "var(--ink-muted)", marginBottom: 14 }}>
                Лимит учитывается при формировании плана и проверке предупреждений.
              </p>
              <input
                type="number"
                min="1000"
                step="500"
                className="input-field"
                style={{ width: "100%", marginBottom: 18 }}
                value={budgetInput}
                onChange={(e) => setBudgetInput(e.target.value)}
              />
              <button type="button" className="btn-lime" onClick={handleSaveSettings}>
                Сохранить настройки
              </button>
            </div>
          </div>
        )}
      </main>

      <nav className="bottom-nav">
        <button
          type="button"
          className={activeTab === "plan" ? "active" : ""}
          onClick={() => setActiveTab("plan")}
        >
          План
        </button>
        <button
          type="button"
          className={activeTab === "pantry" ? "active" : ""}
          onClick={() => setActiveTab("pantry")}
        >
          Продукты
        </button>
        <button
          type="button"
          className={activeTab === "recipes" ? "active" : ""}
          onClick={() => setActiveTab("recipes")}
        >
          Рецепты
        </button>
        <button
          type="button"
          className={activeTab === "settings" ? "active" : ""}
          onClick={() => setActiveTab("settings")}
        >
          Бюджет
        </button>
      </nav>
    </div>
  );
}
