
import os
import json
import time
from datetime import datetime

from prediction_model import (
    train_model,
    predict_density,
    classify_traffic
)

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

LIVE_DATA_PATH = os.path.join(
    BASE_DIR, "data", "live_traffic.json"
)

OUTPUT_PATH = os.path.join(
    BASE_DIR, "data", "ai_prediction.txt"
)

INTERVAL = 3

REQUIRED_ROADS = [
    "R1", "R2", "R3", "R4", "R5", "R6", "R7"
]


def load_live_data():

    if not os.path.exists(LIVE_DATA_PATH):
        raise FileNotFoundError(
            "live_traffic.json bulunamadi!"
        )

    with open(
        LIVE_DATA_PATH,
        "r",
        encoding="utf-8"
    ) as file:
        data = json.load(file)

    if not isinstance(data, list):
        raise ValueError("Canli veri formati hatali!")

    road_data = {}

    for item in data:

        road = str(item.get("road", "")).upper()

        if road not in REQUIRED_ROADS:
            continue

        vehicles = int(item["vehicle_count"])
        speed = float(item["average_speed"])

        if vehicles < 0 or speed < 0:
            raise ValueError(
                f"Gecersiz trafik verisi: {road}"
            )

        road_data[road] = {
            "vehicles": vehicles,
            "speed": speed
        }

    missing_roads = [
        road for road in REQUIRED_ROADS
        if road not in road_data
    ]

    if missing_roads:
        raise ValueError(
            "Eksik yol verileri: "
            + ", ".join(missing_roads)
        )

    return road_data


def save_predictions(predictions):

    os.makedirs(
        os.path.dirname(OUTPUT_PATH),
        exist_ok=True
    )

    temp_path = OUTPUT_PATH + ".tmp"

    with open(
        temp_path,
        "w",
        encoding="utf-8"
    ) as file:

        for road in REQUIRED_ROADS:

            file.write(
                f"{road};{predictions[road]:.2f}\n"
            )

    os.replace(temp_path, OUTPUT_PATH)


def calculate_predictions(model, columns, live_data):

    current_hour = datetime.now().hour

    predictions = {}

    for road in REQUIRED_ROADS:

        vehicles = live_data[road]["vehicles"]
        speed = live_data[road]["speed"]

        density = predict_density(
            model,
            columns,
            vehicles,
            speed,
            current_hour,
            road
        )

        predictions[road] = density

    return predictions


def display_results(live_data, predictions):

    print("\n" + "=" * 65)

    print(
        "SMARTFLOW AI | CONTINUOUS LIVE PREDICTION"
    )

    print(
        "Guncelleme:",
        datetime.now().strftime("%H:%M:%S")
    )

    print("=" * 65)

    print(
        f"{'YOL':<8}"
        f"{'ARAC':<12}"
        f"{'HIZ':<14}"
        f"{'AI RISK':<14}"
        f"{'DURUM'}"
    )

    print("-" * 65)

    for road in REQUIRED_ROADS:

        vehicles = live_data[road]["vehicles"]
        speed = live_data[road]["speed"]
        risk = predictions[road]

        status = classify_traffic(risk)

        print(
            f"{road:<8}"
            f"{vehicles:<12}"
            f"{speed:<14.1f}"
            f"{risk:<14.2f}"
            f"{status}"
        )

    print("-" * 65)

    print("AI tahminleri dosyaya kaydedildi.")

    print(
        f"Sonraki guncelleme: {INTERVAL} saniye"
    )


def run_live_ai_service():

    print("\n" + "=" * 65)

    print("SMARTFLOW AI - CANLI TAHMIN SERVISI")

    print("=" * 65)

    print("\nGradient Boosting modeli egitiliyor...")

    # Model sadece bir kez egitilir.
    model, columns = train_model()

    print("\nModel hazir.")

    print("Canli trafik verisi bekleniyor...")

    while True:

        try:

            live_data = load_live_data()

            predictions = calculate_predictions(
                model,
                columns,
                live_data
            )

            save_predictions(predictions)

            display_results(
                live_data,
                predictions
            )

        except FileNotFoundError as error:

            print(
                f"\nVERI BEKLENIYOR: {error}"
            )

        except (ValueError, KeyError, OSError) as error:

            print(
                f"\nCANLI AI VERI HATASI: {error}"
            )

        except Exception as error:

            print(
                f"\nBEKLENMEYEN AI HATASI: {error}"
            )

        time.sleep(INTERVAL)


if __name__ == "__main__":

    try:
        run_live_ai_service()

    except KeyboardInterrupt:

        print(
            "\nSMARTFLOW CANLI AI SERVISI DURDURULDU."
        )
