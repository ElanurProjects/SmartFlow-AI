
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

# Proje klasörleri
BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / "desktop_ui" / ".env"

# API anahtarını güvenli şekilde yükle
load_dotenv(ENV_PATH)

API_KEY = os.getenv("TOMTOM_API_KEY")

API_URL = (
    "https://api.tomtom.com/traffic/services/4/"
    "flowSegmentData/absolute/10/json"
)


def get_traffic_data(latitude, longitude):
    """Koordinata en yakın yolun gerçek trafik verisini alır."""

    if not API_KEY:
        raise RuntimeError(
            f"TomTom API anahtarı bulunamadı: {ENV_PATH}"
        )

    params = {
        "key": API_KEY,
        "point": f"{latitude},{longitude}",
        "unit": "kmph"
    }

    try:
        response = requests.get(
            API_URL,
            params=params,
            timeout=15
        )

        response.raise_for_status()
        data = response.json().get("flowSegmentData")

        if not data:
            raise RuntimeError("Trafik verisi bulunamadı.")

        current_speed = float(data.get("currentSpeed", 0))
        free_flow_speed = float(data.get("freeFlowSpeed", 0))

        if free_flow_speed > 0:
            risk = max(
                0,
                min(
                    100,
                    round(
                        (1 - current_speed / free_flow_speed) * 100,
                        2
                    )
                )
            )
        else:
            risk = 0

        return {
            "current_speed": current_speed,
            "free_flow_speed": free_flow_speed,
            "risk": risk,
            "confidence": data.get("confidence", 0),
            "road_closure": data.get("roadClosure", False),
            "source": "TOMTOM_REAL_TRAFFIC"
        }

    except requests.RequestException as error:
        raise RuntimeError(
            f"TomTom bağlantı hatası: {error}"
        ) from error


if __name__ == "__main__":
    print("SMARTFLOW - TOMTOM TRAFFIC CONNECTION")

    try:
        # Test için örnek koordinat: İstanbul merkez
        result = get_traffic_data(41.0082, 28.9784)

        print("\nGerçek trafik verisi alındı:")
        print(f"Anlık hız: {result['current_speed']} km/sa")
        print(f"Serbest akış hızı: {result['free_flow_speed']} km/sa")
        print(f"Trafik riski: %{result['risk']}")
        print(f"Güvenilirlik: {result['confidence']}")
        print(f"Yol kapalı mı: {result['road_closure']}")

    except Exception as error:
        print(f"\nHATA: {error}")
