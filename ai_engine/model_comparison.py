
import os
import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DATASETS = {
    "24 KAYITLI MODEL": os.path.join(BASE_DIR, "data", "real_traffic.csv"),
    "500 KAYITLI MODEL": os.path.join(BASE_DIR, "data", "extended_traffic.csv")
}

ROAD_CODES = {f"R{i}": i for i in range(1, 8)}

print("\n========== SMARTFLOW AI ==========")
print("MODEL PERFORMANS KARSILASTIRMASI")

for name, path in DATASETS.items():

    df = pd.read_csv(path, sep=";")

    X = np.array([
        [
            ROAD_CODES[row["road_id"]],
            row["vehicle_count"],
            row["average_speed"],
            row["hour"]
        ]
        for _, row in df.iterrows()
    ])

    y = df["density"].to_numpy()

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

    print("\n----------------------------------")
    print(name)
    print("----------------------------------")
    print(f"Toplam veri : {len(df)}")
    print(f"Egitim      : {len(X_train)}")
    print(f"Test        : {len(X_test)}")
    print(f"MAE         : {mae:.2f}")
    print(f"RMSE        : {rmse:.2f}")
    print(f"R2          : {r2:.4f}")

print("\nKarsilastirma tamamlandi.")
