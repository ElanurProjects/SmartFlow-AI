
import csv

def analyze_traffic():
    print("\n========== TRAFIK ANALIZI ==========")

    with open("data/traffic.csv", "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            road = row["road_id"]
            density = row["density"]
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])

            print(f"\nYol: {road}")
            print(f"Trafik yogunlugu: {density}")
            print(f"Arac sayisi: {vehicles}")
            print(f"Ortalama hiz: {speed} km/s")

            if density == "HIGH":
                print("UYARI: Yogun trafik tespit edildi!")
            elif density == "MEDIUM":
                print("DURUM: Orta yogunluk.")
            else:
                print("DURUM: Trafik akisi normal.")

if __name__ == "__main__":
    analyze_traffic()
