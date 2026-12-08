
import os
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "extended_traffic.csv")

df = pd.read_csv(DATA_PATH, sep=";")

road_codes = {f"R{i}": i for i in range(1, 8)}

X = pd.DataFrame({
    "road_code": df["road_id"].map(road_codes),
    "vehicle_count": df["vehicle_count"],
    "average_speed": df["average_speed"],
    "hour": df["hour"]
})

y = df["density"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42
)

models = {
    "Random Forest": RandomForestRegressor(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=1,
        max_features=1.0,
        random_state=42
    ),
    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=200, max_depth=3, learning_rate=0.05,
        random_state=42
    ),
    "Decision Tree": DecisionTreeRegressor(
        max_depth=12,
        ccp_alpha=0.0,
        random_state=42
    )
}

print("\n========== SMARTFLOW AI ==========")
print("AI ALGORITMA KARSILASTIRMASI")

results = []

for name, model in models.items():
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    results.append((name, mae, rmse, r2))

    print(f"\n{name}")
    print(f"MAE : {mae:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R2  : {r2:.4f}")

best = min(results, key=lambda item: item[1])

print("\n========== EN DUSUK MAE ==========")
print(f"En iyi algoritma: {best[0]}")
print(f"MAE: {best[1]:.2f}")

print("\nKarsilastirma tamamlandi.")
