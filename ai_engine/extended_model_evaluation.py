
import csv
import os
import numpy as np

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "extended_traffic.csv")

ROAD_CODES = {
    f"R{i}": i for i in range(1, 8)
}

X = []
y = []

with open(DATA_PATH, "r", encoding="utf-8-sig") as file:
    reader = csv.DictReader(file, delimiter=";")

    for row in reader:
        X.append([
            ROAD_CODES[row["road_id"]],
            float(row["vehicle_count"]),
            float(row["average_speed"]),
            float(row["hour"])
        ])
        y.append(float(row["density"]))

X = np.array(X)
y = np.array(y)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42
)

model = RandomForestRegressor(
    n_estimators=200,
    max_depth=12,
    min_samples_leaf=1,
    max_features=1.0,
    random_state=42
)

model.fit(X_train, y_train)
predictions = model.predict(X_test)

mae = mean_absolute_error(y_test, predictions)
rmse = np.sqrt(mean_squared_error(y_test, predictions))
r2 = r2_score(y_test, predictions)

print("\n========== SMARTFLOW AI ==========")
print("GENISLETILMIS VERI SETI DEGERLENDIRMESI")

print(f"\nToplam kayit: {len(X)}")
print(f"Egitim kaydi: {len(X_train)}")
print(f"Test kaydi: {len(X_test)}")

print("\nPERFORMANS METRIKLERI")
print(f"MAE : {mae:.2f}")
print(f"RMSE: {rmse:.2f}")
print(f"R2  : {r2:.4f}")

print("\nYOL BAZLI TAHMIN HATALARI")

for road_code in range(1, 8):
    mask = X_test[:, 0] == road_code

    if np.any(mask):
        road_mae = mean_absolute_error(
            y_test[mask], predictions[mask]
        )
        print(f"R{road_code}: MAE = {road_mae:.2f}")

print("\nDegerlendirme tamamlandi.")
