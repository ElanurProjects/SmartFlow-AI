
import csv

def analyze_real_data():
    print("\n========== SMARTFLOW AI VERI ANALIZI ==========")

    with open("data/real_traffic.csv", "r", encoding="utf-8-sig") as file:
        lines = (line for line in file if line.strip())
        reader = csv.DictReader(lines, delimiter=";")

        for row in reader:
            road = row["road_id"]
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])
            hour = int(row["hour"])
            density = round(float(row["density"]))

            print(f"\nYol: {road}")
            print(f"Arac sayisi: {vehicles}")
            print(f"Ortalama hiz: {speed} km/s")
            print(f"Saat: {hour}:00")
            print(f"Trafik yogunlugu: {density}/100")

            if density >= 80:
                print("DURUM: KRITIK TRAFIK!")
            elif density >= 50:
                print("DURUM: YUKSEK TRAFIK!")
            elif density >= 30:
                print("DURUM: ORTA TRAFIK")
            else:
                print("DURUM: NORMAL TRAFIK")

    print("\nVeri analizi tamamlandi!")

if __name__ == "__main__":
    analyze_real_data()



