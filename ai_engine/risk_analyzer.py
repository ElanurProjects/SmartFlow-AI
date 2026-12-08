
import csv

def calculate_risk(speed, vehicles):
    risk = 0

    # Arac sayisina gore risk
    if vehicles >= 500:
        risk += 50
    elif vehicles >= 300:
        risk += 35
    elif vehicles >= 150:
        risk += 20
    else:
        risk += 10

    # Ortalama hiza gore risk
    if speed <= 15:
        risk += 50
    elif speed <= 30:
        risk += 35
    elif speed <= 50:
        risk += 20
    else:
        risk += 10

    return min(risk, 100)


def analyze_risks():
    print("\n========== TRAFIK RISK ANALIZI ==========")

    with open("data/traffic.csv", "r", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            road = row["road_id"]
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])

            risk = calculate_risk(speed, vehicles)

            print(f"\nYol: {road}")
            print(f"Risk Puani: {risk}/100")

            if risk >= 80:
                print("KRITIK RISK!")
            elif risk >= 50:
                print("YUKSEK RISK!")
            elif risk >= 30:
                print("ORTA RISK!")
            else:
                print("DUSUK RISK.")


if __name__ == "__main__":
    analyze_risks()
