
import os
import pandas as pd

from sklearn.ensemble import RandomForestRegressor

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "extended_traffic.csv")

df = pd.read_csv(DATA_PATH, sep=";")

ROAD_CODES = {f"R{i}": i for i in range(1, 8)}

X = pd.DataFrame({
    "road_code": df["road_id"].map(ROAD_CODES),
    "vehicle_count": df["vehicle_count"],
    "average_speed": df["average_speed"],
    "hour": df["hour"]
})

y = df["density"]

model = RandomForestRegressor(
    n_estimators=200,
    max_depth=12,
    min_samples_leaf=1,
    max_features=1.0,
    random_state=42
)

model.fit(X, y)

importance = model.feature_importances_

feature_names = [
    "Road Code",
    "Vehicle Count",
    "Average Speed",
    "Hour"
]

results = sorted(
    zip(feature_names, importance),
    key=lambda x: x[1],
    reverse=True
)

print("\n========== SMARTFLOW AI ==========")
print("FEATURE IMPORTANCE ANALIZI")
print("\nDegiskenlerin model uzerindeki etkisi:\n")

for name, value in results:
    print(f"{name:20} : {value:.4f} (%{value*100:.2f})")

print("\nAnaliz tamamlandi.")
