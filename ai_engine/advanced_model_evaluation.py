
import csv
import os
import numpy as np

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "real_traffic.csv")

ROAD_CODES = {
    "R1": 1,
    "R2": 2,
    "R3": 3,
    "R4": 4,
    "R5": 5,
    "R6": 6,
    "R7": 7
}


def load_data():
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

    return np.array(X), np.array(y)


def evaluate_model():
    print("\n========== SMARTFLOW AI ==========")
    print("AI MODEL PERFORMANS DEGERLENDIRMESI")

    X, y = load_data()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.25,
        random_state=42
    )

    model = RandomForestRegressor(
        n_estimators=200,
        min_samples_leaf=1,
        max_features=1.0,
        random_state=42
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    mae = mean_absolute_error(y_test, predictions)
    rmse = np.sqrt(mean_squared_error(y_test, predictions))
    r2 = r2_score(y_test, predictions)

    print("\nVERI SETI")
    print(f"Toplam kayit: {len(X)}")
    print(f"Egitim kaydi: {len(X_train)}")
    print(f"Test kaydi: {len(X_test)}")

    print("\nPERFORMANS METRIKLERI")
    print(f"MAE : {mae:.2f}")
    print(f"RMSE: {rmse:.2f}")
    print(f"R2  : {r2:.4f}")

    print("\nTAHMIN VE GERCEK DEGERLER")

    for actual, predicted in zip(y_test, predictions):
        print(
            f"Gercek: {actual:.2f} | "
            f"Tahmin: {predicted:.2f} | "
            f"Hata: {abs(actual - predicted):.2f}"
        )

    print("\nDegerlendirme tamamlandi.")


if __name__ == "__main__":
    evaluate_model()
