
import json
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

FUSION_FILE = DATA_DIR / "sensor_fusion.json"
OUTPUT_FILE = DATA_DIR / "traffic_signal_plan.json"

# Güvenli simülasyon sınırları
MIN_GREEN = 15
MAX_GREEN = 60
YELLOW_TIME = 3
CYCLE_TIME = 120

VALID_ROADS = [f"R{i}" for i in range(1, 8)]


def calculate_green_time(density):
    density = max(0.0, min(100.0, float(density)))

    green = MIN_GREEN + (density / 100) * (
        MAX_GREEN - MIN_GREEN
    )

    return round(green, 1)


def load_fusion_data():
    if not FUSION_FILE.exists():
        raise FileNotFoundError(
            "sensor_fusion.json bulunamadi. "
            "Once sensor fusion sistemini calistir."
        )

    with open(FUSION_FILE, "r", encoding="utf-8") as file:
        data = json.load(file)

    roads = data.get("roads", {})

    if not isinstance(roads, dict):
        raise ValueError("Sensor fusion yol verisi gecersiz.")

    return roads


def optimize_signals(roads):
    plan = {}

    for road in VALID_ROADS:
        info = roads.get(road)

        if not isinstance(info, dict):
            continue

        density = info.get("fusion_score", info.get("ai_density"))

        if density is None:
            continue

        try:
            density = float(density)
        except (TypeError, ValueError):
            continue

        if not 0 <= density <= 100:
            continue

        green = calculate_green_time(density)

        if density >= 80:
            status = "KRITIK"
        elif density >= 60:
            status = "YUKSEK"
        elif density >= 30:
            status = "ORTA"
        else:
            status = "NORMAL"

        plan[road] = {
            "density": round(density, 2),
            "traffic_status": status,
            "green_seconds": green,
            "yellow_seconds": YELLOW_TIME,
            "priority": round(density, 2)
        }

    if not plan:
        raise ValueError(
            "Optimizasyon icin gecerli yol yogunlugu bulunamadi."
        )

    return plan


def save_plan(plan):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    result = {
        "system": "SMARTFLOW AI TRAFFIC SIGNAL OPTIMIZER",
        "mode": "SIMULATION_ONLY",
        "cycle_seconds": CYCLE_TIME,
        "physical_signal_control": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "roads": plan
    }

    temporary = OUTPUT_FILE.with_suffix(".tmp")

    with open(temporary, "w", encoding="utf-8") as file:
        json.dump(result, file, indent=4, ensure_ascii=False)

    temporary.replace(OUTPUT_FILE)


def main():
    print("\n======================================")
    print("SMARTFLOW AI - TRAFIK ISIGI OPTIMIZASYONU")
    print("======================================")

    try:
        roads = load_fusion_data()
        plan = optimize_signals(roads)
        save_plan(plan)

        print("\nOPTIMIZE EDILMIS SINYAL PLANI\n")

        for road, info in sorted(plan.items()):
            print(
                f"{road} | Yogunluk: {info['density']:5.1f} "
                f"| Yesil: {info['green_seconds']:4.1f} sn "
                f"| Durum: {info['traffic_status']}"
            )

        print("\n======================================")
        print(f"Sinyal plani: {OUTPUT_FILE}")
        print("Fiziksel sinyal kontrolu: KAPALI")
        print("OPTIMIZASYON TAMAMLANDI")
        print("======================================")

    except Exception as error:
        print(f"HATA: {error}")


if __name__ == "__main__":
    main()

