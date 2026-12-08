
import os
import time

import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import (
    GradientBoostingRegressor,
    RandomForestRegressor
)
from sklearn.tree import DecisionTreeRegressor
from sklearn.metrics import (
    r2_score,
    mean_absolute_error,
    mean_squared_error
)


BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATA_PATH = os.path.join(
    BASE_DIR, "data", "extended_traffic.csv"
)

TARGET_COLUMN = "density"

RANDOM_STATE = 42
TEST_SIZE = 0.20


def load_dataset():
    if not os.path.isfile(DATA_PATH):
        raise FileNotFoundError(
            f"Dataset bulunamadi: {DATA_PATH}"
        )

    try:
        df = pd.read_csv(DATA_PATH, sep=";")

        if len(df.columns) == 1:
            df = pd.read_csv(DATA_PATH)

    except Exception as error:
        raise ValueError(
            f"Dataset okunamadi: {error}"
        ) from error

    df.columns = [
        str(column).strip().lower()
        for column in df.columns
    ]

    if TARGET_COLUMN not in df.columns:
        raise ValueError(
            f"'{TARGET_COLUMN}' hedef sutunu bulunamadi. "
            f"Mevcut sutunlar: {list(df.columns)}"
        )

    df[TARGET_COLUMN] = pd.to_numeric(
        df[TARGET_COLUMN],
        errors="coerce"
    )

    df = df.dropna(subset=[TARGET_COLUMN])

    # Sayisal ozellikleri kullan.
    features = df.drop(columns=[TARGET_COLUMN])

    features = features.apply(
        pd.to_numeric,
        errors="coerce"
    )

    # Tamamen bos veya kullanilamayan sutunlari kaldir.
    features = features.dropna(axis=1, how="all")

    if features.empty:
        raise ValueError(
            "Model egitimi icin kullanilabilir sayisal "
            "ozellik bulunamadi."
        )

    # Sonsuz degerleri eksik deger olarak ele al.
    features = features.replace(
        [float("inf"), float("-inf")],
        float("nan")
    )

    valid_rows = features.notna().any(axis=1)

    features = features.loc[valid_rows]
    target = df.loc[valid_rows, TARGET_COLUMN]

    if len(features) < 10:
        raise ValueError(
            "Model degerlendirmesi icin en az 10 "
            "gecerli veri kaydi gerekli."
        )

    if target.nunique() < 2:
        raise ValueError(
            "Hedef sutununda yeterli farkli deger yok."
        )

    return features, target


def build_models():
    return {
        "Gradient Boosting": GradientBoostingRegressor(
            n_estimators=200,
            max_depth=3,
            learning_rate=0.05,
            min_samples_leaf=1,
            max_features=None,
            ccp_alpha=0.0,
            random_state=RANDOM_STATE
        ),

        "Random Forest": RandomForestRegressor(
            n_estimators=200,
            max_depth=None,
            min_samples_leaf=1,
            max_features=1.0,
            ccp_alpha=0.0,
            random_state=RANDOM_STATE,
            n_jobs=-1
        ),

        "Decision Tree": DecisionTreeRegressor(
            random_state=RANDOM_STATE,
            max_depth=None,
            min_samples_leaf=1,
            max_features=None,
            ccp_alpha=0.0
        )
    }


def evaluate_models():
    X, y = load_dataset()

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE
    )

    results = {}

    for model_name, model in build_models().items():

        pipeline = Pipeline(
            steps=[
                (
                    "imputer",
                    SimpleImputer(strategy="median")
                ),
                (
                    "model",
                    model
                )
            ],
            memory=None
        )

        start_time = time.perf_counter()

        pipeline.fit(X_train, y_train)

        predictions = pipeline.predict(X_test)

        elapsed_time = (
            time.perf_counter() - start_time
        )

        r2 = r2_score(y_test, predictions)

        mae = mean_absolute_error(
            y_test,
            predictions
        )

        rmse = mean_squared_error(
            y_test,
            predictions
        ) ** 0.5

        results[model_name] = {
            "r2": float(r2),
            "mae": float(mae),
            "rmse": float(rmse),
            "time": float(elapsed_time),
            "train_count": len(X_train),
            "test_count": len(X_test)
        }

    return {
        "dataset_count": len(X),
        "feature_count": X.shape[1],
        "train_count": len(X_train),
        "test_count": len(X_test),
        "target": TARGET_COLUMN,
        "results": results
    }


if __name__ == "__main__":

    try:
        report = evaluate_models()

        print("\n========== SMARTFLOW AI MODEL EVALUATION ==========")
        print(f"Dataset records : {report['dataset_count']}")
        print(f"Feature count   : {report['feature_count']}")
        print(f"Training records: {report['train_count']}")
        print(f"Testing records : {report['test_count']}")
        print(f"Target column   : {report['target']}")

        print("\nMODEL RESULTS")

        for name, metrics in report["results"].items():
            print(f"\n{name}")
            print(f"R2   : {metrics['r2']:.4f}")
            print(f"MAE  : {metrics['mae']:.4f}")
            print(f"RMSE : {metrics['rmse']:.4f}")
            print(f"Time : {metrics['time']:.4f} seconds")

        print("\nEvaluation completed.")

    except Exception as error:
        print(f"\nEVALUATION ERROR: {error}")

