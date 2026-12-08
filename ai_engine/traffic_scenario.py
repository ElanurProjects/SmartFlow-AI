import numpy as np
from sklearn.ensemble import RandomForestRegressor


# Ornek egitim verileri
X = np.array([
    [120, 65, 8],
    [250, 40, 9],
    [480, 15, 18],
    [90, 70, 7],
    [520, 10, 20],
    [300, 35, 12],
    [180, 55, 10],
    [400, 25, 15],
    [350, 30, 14],
    [150, 60, 8]
])

y = np.array([15, 40, 90, 10, 95, 55, 25, 75, 65, 20])


def get_decision_message(prediction):
    if prediction >= 80:
        return "KARAR: KRITIK - Acil mudahale gerekli!"
    if prediction >= 50:
        return "KARAR: YUKSEK - Alternatif rota oner."
    if prediction >= 30:
        return "KARAR: ORTA - Trafik takip edilmeli."
    return "KARAR: NORMAL - Rota kullanilabilir."


def print_scenario_report(name, values, prediction):
    print(f"\nSenaryo: {name}")
    print(f"Arac sayisi: {values[0]}")
    print(f"Ortalama hiz: {values[1]} km/s")
    print(f"Saat: {values[2]}:00")
    print(f"Tahmini yogunluk: {prediction:.2f}/100")
    print(get_decision_message(prediction))


def run_simulation():
    model = RandomForestRegressor(
        n_estimators=100,
        min_samples_leaf=1,
        max_features=1.0,
        random_state=42
    )
    model.fit(X, y)

    scenarios = {
        "NORMAL TRAFIK": [100, 70, 10],
        "YOGUN TRAFIK": [350, 30, 17],
        "KRITIK TRAFIK": [550, 8, 18]
    }

    print("\n========== SMARTFLOW AI ==========")
    print("TRAFIK SENARYO SIMULASYONU")

    for name, values in scenarios.items():
        prediction = model.predict(
            np.array([values])
        )[0]
        print_scenario_report(name, values, prediction)

    print("\nSenaryo simulasyonu tamamlandi!")


if __name__ == "__main__":
    run_simulation()