
import os
import math
import numpy as np
import pandas as pd

from sklearn.ensemble import GradientBoostingRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(BASE_DIR, "data", "extended_traffic.csv")

VALID_ROADS = [f"R{i}" for i in range(1, 8)]

FEATURE_COLUMNS = [
    "vehicle_count",
    "average_speed",
    "hour_sin",
    "hour_cos"
]


def load_data():
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(
            f"Veri seti bulunamadi: {DATA_PATH}"
        )

    df = pd.read_csv(DATA_PATH, sep=";")

    required = [
        "road_id",
        "vehicle_count",
        "average_speed",
        "hour",
        "density"
    ]

    missing = [
        column for column in required
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Eksik veri seti sutunlari: {missing}"
        )

    df = df[required].copy()

    df["road_id"] = (
        df["road_id"]
        .astype(str)
        .str.strip()
        .str.upper()
    )

    for column in [
        "vehicle_count",
        "average_speed",
        "hour",
        "density"
    ]:
        df[column] = pd.to_numeric(
            df[column],
            errors="coerce"
        )

    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    df = df.dropna()

    df = df[
        df["road_id"].isin(VALID_ROADS)
        & (df["vehicle_count"] >= 0)
        & (df["average_speed"] >= 0)
        & (df["hour"].between(0, 23))
        & (df["density"].between(0, 100))
    ].copy()

    if len(df) < 20:
        raise ValueError(
            "Model egitimi icin yeterli veri yok. "
            f"Gecerli kayit sayisi: {len(df)}"
        )

    available_roads = set(df["road_id"].unique())

    missing_roads = (
        set(VALID_ROADS) - available_roads
    )

    if missing_roads:
        raise ValueError(
            f"Egitim verisinde eksik yollar: "
            f"{sorted(missing_roads)}"
        )

    df["hour_sin"] = np.sin(
        2 * np.pi * df["hour"] / 24
    )

    df["hour_cos"] = np.cos(
        2 * np.pi * df["hour"] / 24
    )

    df = pd.get_dummies(
        df,
        columns=["road_id"],
        dtype=int
    )

    return df


def train_model():
    df = load_data()

    X = df.drop(
        columns=["density", "hour"]
    )

    y = df["density"]

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=42
    )

    model = GradientBoostingRegressor(
        n_estimators=200,
        max_depth=3,
        learning_rate=0.05,
        loss="squared_error",
        random_state=42
    )

    model.fit(X_train, y_train)

    predictions = model.predict(X_test)

    r2 = r2_score(y_test, predictions)
    mae = mean_absolute_error(y_test, predictions)

    rmse = np.sqrt(
        mean_squared_error(y_test, predictions)
    )

    baseline_predictions = np.full(
        len(y_test),
        y_train.mean()
    )

    baseline_mae = mean_absolute_error(
        y_test,
        baseline_predictions
    )

    print("\n" + "=" * 50)
    print("SMARTFLOW AI - MODEL DEGERLENDIRMESI")
    print("=" * 50)

    print(f"Egitim kaydi       : {len(X_train)}")
    print(f"Test kaydi         : {len(X_test)}")
    print(f"R2                 : {r2:.4f}")
    print(f"MAE                : {mae:.4f}")
    print(f"RMSE               : {rmse:.4f}")
    print(f"Baseline MAE       : {baseline_mae:.4f}")

    if mae < baseline_mae:
        print("MODEL DURUMU       : Baseline modelden iyi")
    else:
        print("MODEL DURUMU       : Gelistirme gerekiyor")

    print("=" * 50)

    return model, X.columns.tolist()


def predict_density(
    model,
    columns,
    vehicles,
    speed,
    hour,
    road
):
    road = str(road).strip().upper()

    if road not in VALID_ROADS:
        raise ValueError(
            f"Gecersiz yol: {road}. "
            "R1-R7 arasinda bir yol girin."
        )

    try:
        vehicles = float(vehicles)
        speed = float(speed)
        hour = float(hour)
    except (TypeError, ValueError):
        raise ValueError(
            "Trafik bilgileri sayisal olmalidir!"
        )

    values = [vehicles, speed, hour]

    if not all(math.isfinite(value) for value in values):
        raise ValueError(
            "Trafik bilgilerinde gecersiz sayi var!"
        )

    if vehicles < 0 or speed < 0:
        raise ValueError(
            "Arac sayisi ve hiz negatif olamaz!"
        )

    if not 0 <= hour <= 23:
        raise ValueError(
            "Saat 0 ile 23 arasinda olmalidir!"
        )

    data = {
        "vehicle_count": vehicles,
        "average_speed": speed,
        "hour_sin": math.sin(
            2 * math.pi * hour / 24
        ),
        "hour_cos": math.cos(
            2 * math.pi * hour / 24
        )
    }

    road_column = "road_id_" + road

    if road_column not in columns:
        raise ValueError(
            f"{road} yolu model egitiminde bulunamadi!"
        )

    for column in columns:
        if column.startswith("road_id_"):
            data[column] = int(column == road_column)

    traffic = pd.DataFrame(
        [data]
    ).reindex(
        columns=columns,
        fill_value=0
    )

    prediction = float(
        model.predict(traffic)[0]
    )

    return max(
        0.0,
        min(100.0, prediction)
    )


def classify_traffic(density):
    if density >= 80:
        return "KRITIK"

    elif density >= 60:
        return "YUKSEK"

    elif density >= 30:
        return "ORTA"

    return "DUSUK"


def main():
    try:
        print("SMARTFLOW AI - GELISMIS TAHMIN MOTORU")

        model, columns = train_model()

        vehicles = int(
            input("\nArac sayisi: ")
        )

        speed = float(
            input("Ortalama hiz (km/h): ")
        )

        hour = int(
            input("Saat (0-23): ")
        )

        road = input(
            "Yol (R1-R7): "
        ).strip().upper()

        prediction = predict_density(
            model,
            columns,
            vehicles,
            speed,
            hour,
            road
        )

        print("\n========== SMARTFLOW AI SONUCU ==========")

        print(
            f"Tahmini yogunluk: {prediction:.2f}/100"
        )

        print(
            f"Trafik durumu: {classify_traffic(prediction)}"
        )

    except Exception as error:
        print(f"\nHATA: {error}")


if __name__ == "__main__":
    main()
