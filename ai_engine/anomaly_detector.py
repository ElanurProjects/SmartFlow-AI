
import numpy as np
from sklearn.ensemble import IsolationForest

# Ornek normal trafik verileri
normal_traffic = np.array([
    [100, 70, 8],
    [120, 65, 9],
    [150, 60, 10],
    [180, 55, 11],
    [200, 50, 12],
    [220, 48, 13],
    [250, 45, 14],
    [280, 40, 15],
    [300, 38, 16],
    [320, 35, 17],
    [180, 55, 18],
    [140, 62, 19]
])

model = IsolationForest(
    contamination=0.15,
    random_state=42
)

model.fit(normal_traffic)

# Test edilecek trafik durumlari
test_data = np.array([
    [160, 58, 10],
    [600, 5, 18],
    [250, 42, 14],
    [700, 3, 20]
])

predictions = model.predict(test_data)

print("\n========== SMARTFLOW AI ==========")
print("ANOMALI TESPIT SISTEMI")

for i, (traffic, result) in enumerate(
    zip(test_data, predictions), 1
):
    vehicles, speed, hour = traffic

    print(f"\nTrafik kaydi {i}")
    print(f"Arac sayisi: {vehicles}")
    print(f"Ortalama hiz: {speed} km/s")
    print(f"Saat: {hour}:00")

    if result == -1:
        print("UYARI: ANORMAL TRAFIK DURUMU TESPIT EDILDI!")
    else:
        print("DURUM: Normal trafik davranisi")

print("\nAnomali analizi tamamlandi!")
