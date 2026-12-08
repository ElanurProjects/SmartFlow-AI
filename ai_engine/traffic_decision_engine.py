
import json
import math
from pathlib import Path
from datetime import datetime, timezone

import pandas as pd
from sklearn.ensemble import IsolationForest

from prediction_model import (
    load_data,
    train_model,
    predict_density,
    classify_traffic
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

DECISION_FILE = DATA_DIR / "traffic_decisions.json"
FUSION_FILE = DATA_DIR / "sensor_fusion.json"

VALID_ROADS = [f"R{i}" for i in range(1, 8)]


# =====================================================
# JSON SAFE CONVERSION
# =====================================================

def json_safe(value):
    if hasattr(value, "item"):
        return json_safe(value.item())

    if isinstance(value, dict):
        return {
            str(key): json_safe(val)
            for key, val in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]

    if isinstance(value, bool):
        return value

    if isinstance(value, float) and not math.isfinite(value):
        return None

    return value


def save_json_safely(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    temporary_file = path.with_suffix(".tmp")

    with open(temporary_file, "w", encoding="utf-8") as file:
        json.dump(
            json_safe(data),
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    temporary_file.replace(path)


# =====================================================
# ANOMALY DETECTION
# =====================================================

def train_anomaly_model(columns):
    df = load_data()

    X = df.drop(
        columns=["density", "hour"],
        errors="ignore"
    )

    model = IsolationForest(
        contamination=0.03,
        random_state=42
    )

    model.fit(X[columns])

    return model


def detect_anomaly(model, columns, vehicles, speed, hour, road):
    data = {
        "vehicle_count": vehicles,
        "average_speed": speed,
        "hour_sin": math.sin(2 * math.pi * hour / 24),
        "hour_cos": math.cos(2 * math.pi * hour / 24)
    }

    for column in columns:
        if column.startswith("road_id_"):
            data[column] = int(column == "road_id_" + road)

    traffic = pd.DataFrame([data]).reindex(
        columns=columns,
        fill_value=0
    )

    result = model.predict(traffic)[0] == -1

    return bool(result)


# =====================================================
# DECISION ENGINE
# =====================================================

def determine_decision(density):
    if density >= 80:
        return {
            "decision": "KRITIK TRAFIK",
            "priority": "ACIL",
            "action": "ALTERNATIF ROTA VE ACIL MUDAHALE",
            "signal": "YESIL SURESI AZALTILMALI",
            "monitoring": "ANLIK"
        }

    if density >= 60:
        return {
            "decision": "YUKSEK TRAFIK",
            "priority": "YUKSEK",
            "action": "ALTERNATIF GUZERGAH DEGERLENDIR",
            "signal": "YESIL SURESI OPTIMIZE EDILMELI",
            "monitoring": "SIK"
        }

    if density >= 30:
        return {
            "decision": "ORTA TRAFIK",
            "priority": "ORTA",
            "action": "TRAFIGI YAKINDAN IZLE",
            "signal": "MEVCUT SURELER KORUNMALI",
            "monitoring": "DUZENLI"
        }

    return {
        "decision": "NORMAL TRAFIK",
        "priority": "DUSUK",
        "action": "MEVCUT ROTA KULLANILABILIR",
        "signal": "NORMAL CALISMA",
        "monitoring": "NORMAL"
    }


# =====================================================
# DECISION RECORD
# =====================================================

def save_decision(record):
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    try:
        if DECISION_FILE.exists():
            with open(DECISION_FILE, "r", encoding="utf-8") as file:
                loaded_records = json.load(file)

            records = (
                loaded_records
                if isinstance(loaded_records, list)
                else []
            )
        else:
            records = []

    except (json.JSONDecodeError, OSError):
        records = []

    records.append(json_safe(record))
    records = records[-1000:]

    save_json_safely(DECISION_FILE, records)


# =====================================================
# SENSOR FUSION UPDATE
# =====================================================

def update_sensor_fusion(road, density, decision, priority):
    if not FUSION_FILE.exists():
        print("Sensor fusion dosyasi bulunamadi.")
        return

    try:
        with open(FUSION_FILE, "r", encoding="utf-8") as file:
            fusion = json.load(file)

        if not isinstance(fusion, dict):
            raise ValueError("Sensor fusion JSON formati gecersiz.")

        roads = fusion.get("roads", {})

        if road not in roads:
            print(f"{road} sensor fusion kaydinda bulunamadi.")
            return

        roads[road]["decision_engine"] = {
            "ai_density": round(float(density), 2),
            "decision": str(decision),
            "priority": str(priority),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        save_json_safely(FUSION_FILE, fusion)

        print("Sensor fusion basariyla guncellendi.")

    except (OSError, ValueError, AttributeError, TypeError) as error:
        print(f"Sensor fusion guncellenemedi: {error}")


# =====================================================
# MAIN
# =====================================================

def main():
    print("\n========== SMARTFLOW AI ==========")
    print("AKILLI TRAFIK KARAR VE MUDAHALE MOTORU")

    try:
        model, columns = train_model()
        anomaly_model = train_anomaly_model(columns)

        vehicles = int(input("\nArac sayisi: "))
        speed = float(input("Ortalama hiz (km/s): "))
        hour = int(input("Saat (0-23): "))
        road = input("Yol (R1-R7): ").strip().upper()

        if vehicles < 0 or speed < 0 or not 0 <= hour <= 23:
            raise ValueError("Gecersiz trafik bilgisi!")

        if not math.isfinite(speed):
            raise ValueError("Hiz degeri gecerli degil!")

        if road not in VALID_ROADS:
            raise ValueError("Gecersiz yol!")

        density = float(
            predict_density(
                model,
                columns,
                vehicles,
                speed,
                hour,
                road
            )
        )

        if not math.isfinite(density):
            raise ValueError("AI tahmini gecerli degil!")

        density = max(0.0, min(100.0, density))

        anomaly = bool(
            detect_anomaly(
                anomaly_model,
                columns,
                vehicles,
                speed,
                hour,
                road
            )
        )

        decision = determine_decision(density)

        if anomaly:
            decision["priority"] = (
                "ACIL" if density >= 60 else "KONTROL"
            )

            decision["action"] += (
                " - ANOMALI VERISI INCELENMELI"
            )

        traffic_status = classify_traffic(density)

        record = {
            "road": road,
            "vehicle_count": int(vehicles),
            "average_speed": float(speed),
            "hour": int(hour),
            "predicted_density": round(density, 2),
            "traffic_status": str(traffic_status),
            "anomaly_detected": bool(anomaly),
            "decision": decision["decision"],
            "priority": decision["priority"],
            "recommended_action": decision["action"],
            "traffic_signal_recommendation": decision["signal"],
            "monitoring_level": decision["monitoring"],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        save_decision(record)

        update_sensor_fusion(
            road,
            density,
            decision["decision"],
            decision["priority"]
        )

        print("\n========== TRAFIK ANALIZI ==========")
        print(f"Yol                 : {road}")
        print(f"Arac sayisi         : {vehicles}")
        print(f"Ortalama hiz        : {speed:.2f} km/s")
        print(f"Tahmini yogunluk    : {density:.2f}/100")
        print(f"Trafik durumu       : {traffic_status}")
        print(
            f"Anomali             : "
            f"{'TESPIT EDILDI' if anomaly else 'NORMAL'}"
        )

        print("\n========== AKILLI KARAR ==========")
        print(f"Karar               : {decision['decision']}")
        print(f"Oncelik             : {decision['priority']}")
        print(f"Mudahale            : {decision['action']}")
        print(f"Sinyal onerisi      : {decision['signal']}")
        print(f"Izleme seviyesi     : {decision['monitoring']}")

        print("\n========== SISTEM ==========")
        print(f"Karar kaydi         : {DECISION_FILE}")
        print("Karar JSON          : BASARIYLA KAYDEDILDI")

        print("\nSMARTFLOW AI KARAR ANALIZI TAMAMLANDI!")

    except Exception as error:
        print(f"\nHATA: {error}")


if __name__ == "__main__":
    main()
