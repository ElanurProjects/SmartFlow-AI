
import json
import os
import random
import sys
import time

from pathlib import Path
from datetime import datetime, timezone

import requests
from dotenv import load_dotenv


# ============================================================
# SMARTFLOW AI - LIVE TRAFFIC DATA ENGINE
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

OUTPUT_PATH = DATA_DIR / "live_traffic.json"
YOLO_PATH = DATA_DIR / "vehicle_count.json"
EVENT_PATH = DATA_DIR / "traffic_events.json"

ENV_PATH = BASE_DIR / "desktop_ui" / ".env"

DATA_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ENV_PATH)

API_KEY = os.getenv("TOMTOM_API_KEY")

API_URL = (
    "https://api.tomtom.com/traffic/services/4/"
    "flowSegmentData/absolute/10/json"
)

REQUEST_TIMEOUT = 15
YOLO_MAX_AGE_SECONDS = 180
YOLO_ROAD = "R1"

MAX_EVENT_HISTORY = 2000
MAX_LIVE_DATA_AGE = 180

SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "SmartFlowAI/1.0"
})


# ============================================================
# ROAD CONFIGURATION
# ============================================================

ROADS = {
    "R1": {
        "vehicles": 120,
        "speed": 65,
        "lat": 40.9980,
        "lon": 29.0380
    },
    "R2": {
        "vehicles": 250,
        "speed": 40,
        "lat": 41.0120,
        "lon": 29.0220
    },
    "R3": {
        "vehicles": 480,
        "speed": 15,
        "lat": 40.9980,
        "lon": 29.0820
    },
    "R4": {
        "vehicles": 90,
        "speed": 70,
        "lat": 41.0080,
        "lon": 29.0700
    },
    "R5": {
        "vehicles": 350,
        "speed": 30,
        "lat": 41.0140,
        "lon": 29.0300
    },
    "R6": {
        "vehicles": 200,
        "speed": 45,
        "lat": 40.9820,
        "lon": 29.1150
    },
    "R7": {
        "vehicles": 420,
        "speed": 22,
        "lat": 40.9990,
        "lon": 29.0800
    }
}


# ============================================================
# GENERAL UTILITIES
# ============================================================

def now_text():
    return datetime.now(timezone.utc).astimezone().isoformat()


def get_data_age(timestamp):

    if not isinstance(timestamp, str):
        raise ValueError("INVALID_TIMESTAMP")

    recorded_at = datetime.fromisoformat(
        timestamp.replace("Z", "+00:00")
    )

    if recorded_at.tzinfo is None:
        recorded_at = recorded_at.replace(
            tzinfo=timezone.utc
        )

    return (
        datetime.now(timezone.utc) -
        recorded_at.astimezone(timezone.utc)
    ).total_seconds()


def safe_float(value, default=None):

    try:
        if value is None or isinstance(value, bool):
            return default

        result = float(value)

        if result != result:
            return default

        if result in (float("inf"), float("-inf")):
            return default

        return result

    except (ValueError, TypeError, OverflowError):
        return default


def atomic_save_json(path, data):

    temp_path = path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    os.replace(temp_path, path)


# ============================================================
# TRAFFIC CLASSIFICATION
# ============================================================

def classify_traffic(vehicles, speed):

    if vehicles >= 450 or speed <= 15:
        return "KRITIK"

    if vehicles >= 300 or speed <= 30:
        return "YOGUN"

    if vehicles >= 150 or speed <= 45:
        return "ORTA"

    return "NORMAL"


def classify_risk(risk):

    if risk is None:
        return "BILINMIYOR"

    if risk >= 75:
        return "KRITIK"

    if risk >= 50:
        return "YUKSEK"

    if risk >= 25:
        return "ORTA"

    return "DUSUK"


# ============================================================
# YOLO DATA
# ============================================================

def empty_yolo_data():

    return {
        "yolo_available": False,
        "yolo_passages": None,
        "yolo_vehicle_counts": None,
        "yolo_timestamp": None,
        "yolo_source": None,
        "yolo_measurement_type": None,
        "yolo_elapsed_seconds": None,
        "yolo_vehicles_per_minute": None,
        "yolo_status": "NO_DATA"
    }


def validate_yolo_metadata(data):

    if not isinstance(data, dict):
        return False

    if str(data.get("road", "")).upper() != YOLO_ROAD:
        return False

    if data.get("status") != "ACTIVE":
        return False

    if data.get("measurement_type") != "LINE_CROSSING_COUNT":
        return False

    if data.get("source") not in (
        "LIVE_CAMERA",
        "RECORDED_VIDEO"
    ):
        return False

    return True


def validate_yolo_frame_count(data):

    frame_count = data.get("frame_count")

    return (
        isinstance(frame_count, int)
        and not isinstance(frame_count, bool)
        and frame_count > 0
    )


def normalize_yolo_counts(raw_counts):

    if not isinstance(raw_counts, dict):
        return None

    vehicle_types = [
        "Car",
        "Motorcycle",
        "Bus",
        "Truck"
    ]

    normalized = {}

    for vehicle in vehicle_types:

        value = raw_counts.get(vehicle)

        if (
            not isinstance(value, int)
            or isinstance(value, bool)
            or value < 0
        ):
            return None

        normalized[vehicle] = value

    return normalized


def validate_yolo_total(data, normalized):

    total = data.get("total_counted")

    if (
        not isinstance(total, int)
        or isinstance(total, bool)
        or total < 0
        or total != sum(normalized.values())
    ):
        return None

    return total


def print_yolo_status(road, total, rate, age):

    print(
        f"[YOLO] {road}: AKTIF | "
        f"Arac gecisi={total} | "
        f"Arac/dakika={rate} | "
        f"Veri yasi={int(age)} saniye",
        flush=True
    )


def load_yolo_data(road):

    if road != YOLO_ROAD or not YOLO_PATH.exists():
        return empty_yolo_data()

    try:

        with open(
            YOLO_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        if not validate_yolo_metadata(data):
            return empty_yolo_data()

        timestamp = data.get("timestamp")
        age = get_data_age(timestamp)

        if age < 0 or age > YOLO_MAX_AGE_SECONDS:
            return empty_yolo_data()

        if not validate_yolo_frame_count(data):
            return empty_yolo_data()

        normalized = normalize_yolo_counts(
            data.get("vehicle_counts")
        )

        if normalized is None:
            return empty_yolo_data()

        total = validate_yolo_total(data, normalized)

        if total is None:
            return empty_yolo_data()

        elapsed = safe_float(
            data.get("elapsed_seconds")
        )

        if elapsed is None or elapsed <= 0:
            return empty_yolo_data()

        rate = round(
            total / (elapsed / 60),
            2
        )

        print_yolo_status(
            road,
            total,
            rate,
            age
        )

        return {
            "yolo_available": True,
            "yolo_passages": total,
            "yolo_vehicle_counts": normalized,
            "yolo_timestamp": timestamp,
            "yolo_source": "YOLOV8",
            "yolo_measurement_type": "LINE_CROSSING_COUNT",
            "yolo_elapsed_seconds": elapsed,
            "yolo_vehicles_per_minute": rate,
            "yolo_status": "ACTIVE"
        }

    except (
        OSError,
        ValueError,
        TypeError
    ) as error:

        print(
            f"[YOLO] Veri okunamadi: {error}",
            flush=True
        )

        return empty_yolo_data()


# ============================================================
# TOMTOM LIVE TRAFFIC
# ============================================================

def get_tomtom_traffic(road_info):

    if not API_KEY:
        raise RuntimeError("API_KEY_MISSING")

    response = SESSION.get(
        API_URL,
        params={
            "key": API_KEY,
            "point": (
                f'{road_info["lat"]},'
                f'{road_info["lon"]}'
            ),
            "unit": "KMPH"
        },
        timeout=REQUEST_TIMEOUT
    )

    response.raise_for_status()

    payload = response.json()

    segment = payload.get("flowSegmentData")

    if not isinstance(segment, dict):
        raise RuntimeError("TRAFFIC_DATA_MISSING")

    speed = safe_float(
        segment.get("currentSpeed")
    )

    free_speed = safe_float(
        segment.get("freeFlowSpeed")
    )

    if speed is None or not 0 < speed <= 300:
        raise RuntimeError("INVALID_CURRENT_SPEED")

    if free_speed is None or not 0 < free_speed <= 300:
        raise RuntimeError("INVALID_FREE_FLOW_SPEED")

    # Gercek hiz kaybi
    risk = round(
        max(
            0,
            min(
                100,
                (1 - speed / free_speed) * 100
            )
        ),
        2
    )

    # TomTom arac sayisi sunmadigi icin tahmini deger kullanilir.
    estimated_vehicles = round(
        road_info["vehicles"] * (1 + risk / 100)
    )

    estimated_vehicles = max(
        0,
        min(1000, estimated_vehicles)
    )

    confidence = safe_float(
        segment.get("confidence")
    )

    result = {
        "vehicle_count": estimated_vehicles,
        "vehicle_count_source": "ESTIMATED_BASELINE",
        "vehicle_count_is_estimated": True,

        "average_speed": round(speed, 2),
        "status": classify_traffic(
            estimated_vehicles,
            speed
        ),

        "traffic_risk": risk,
        "risk_level": classify_risk(risk),

        "free_flow_speed": round(free_speed, 2),
        "confidence": confidence,

        "road_closure": bool(
            segment.get("roadClosure", False)
        ),

        "tomtom_frc": segment.get("frc"),

        "current_travel_time": segment.get(
            "currentTravelTime"
        ),

        "free_flow_travel_time": segment.get(
            "freeFlowTravelTime"
        ),

        "matched_coordinates": segment.get(
            "coordinates"
        ),

        "source": "TOMTOM_REAL"
    }

    print(
        f'[TOMTOM RAW] '
        f'Hiz={speed} | '
        f'Serbest={free_speed} | '
        f'Risk={risk} | '
        f'FRC={result["tomtom_frc"]} | '
        f'Guven={confidence}',
        flush=True
    )

    return result


# ============================================================
# SIMULATION FALLBACK
# ============================================================

def generate_simulated_road(road_info):

    vehicles = max(
        0,
        road_info["vehicles"] + random.randint(-80, 100)
    )

    speed = max(
        5,
        min(
            120,
            road_info["speed"] + random.randint(-15, 15)
        )
    )

    return {
        "vehicle_count": vehicles,
        "vehicle_count_source": "SIMULATED",
        "vehicle_count_is_estimated": True,

        "average_speed": speed,
        "status": classify_traffic(
            vehicles,
            speed
        ),

        "traffic_risk": None,
        "risk_level": "BILINMIYOR",

        "free_flow_speed": None,
        "confidence": None,

        "road_closure": False,

        "tomtom_frc": None,
        "current_travel_time": None,
        "free_flow_travel_time": None,
        "matched_coordinates": None,

        "source": "SIMULATED"
    }


# ============================================================
# LIVE DATA GENERATION
# ============================================================

def get_road_traffic_result(road, info):

    try:

        result = get_tomtom_traffic(info)

        print(
            f"[TOMTOM] {road}: "
            "Gercek API verisi alindi.",
            flush=True
        )

        return result

    except requests.RequestException as error:

        code = (
            error.response.status_code
            if error.response is not None
            else "NETWORK"
        )

        print(
            f"[TOMTOM] {road}: "
            f"Baglanti hatasi ({code}). "
            "Simulasyon kullaniliyor.",
            flush=True
        )

        return generate_simulated_road(info)

    except (
        RuntimeError,
        ValueError,
        TypeError,
        KeyError
    ) as error:

        print(
            f"[TOMTOM] {road}: "
            f"Veri kullanilamadi ({error}). "
            "Simulasyon kullaniliyor.",
            flush=True
        )

        return generate_simulated_road(info)


def build_road_data(road, update_time, result):

    yolo = load_yolo_data(road)

    return {
        "road": road,
        "timestamp": update_time,

        "vehicle_count": result["vehicle_count"],
        "vehicle_count_source": result["vehicle_count_source"],
        "vehicle_count_is_estimated": result["vehicle_count_is_estimated"],

        "average_speed": result["average_speed"],
        "status": result["status"],

        "traffic_risk": result["traffic_risk"],
        "risk_level": result["risk_level"],

        "free_flow_speed": result["free_flow_speed"],
        "confidence": result["confidence"],
        "road_closure": result["road_closure"],

        "tomtom_frc": result["tomtom_frc"],
        "current_travel_time": result["current_travel_time"],
        "free_flow_travel_time": result["free_flow_travel_time"],
        "matched_coordinates": result["matched_coordinates"],

        "source": result["source"],

        **yolo
    }


def generate_live_data():

    traffic_data = []

    update_time = now_text()

    for road, info in ROADS.items():

        result = get_road_traffic_result(
            road,
            info
        )

        road_data = build_road_data(
            road,
            update_time,
            result
        )

        traffic_data.append(road_data)

    return traffic_data


# ============================================================
# PREVIOUS TRAFFIC DATA
# ============================================================

def load_previous_data():

    if not OUTPUT_PATH.exists():
        return {}

    try:

        with open(
            OUTPUT_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            previous = json.load(file)

        if not isinstance(previous, list):
            return {}

        return {
            item.get("road"): item
            for item in previous
            if isinstance(item, dict)
            and item.get("road")
        }

    except (OSError, ValueError):
        return {}


# ============================================================
# EVENT MANAGEMENT
# ============================================================

def append_event(
    events,
    item,
    timestamp,
    event_type,
    severity,
    description,
    action
):

    events.append({
        "event_id": (
            f'{item["road"]}_{event_type}_'
            f"{timestamp}"
        ),

        "road": item["road"],
        "event_type": event_type,
        "severity": severity,

        "description": description,
        "recommended_action": action,

        "source": item["source"],
        "timestamp": timestamp
    })


def detect_road_condition_events(item, timestamp, events):

    if item["road_closure"]:

        append_event(
            events,
            item,
            timestamp,
            "ROAD_CLOSURE",
            "CRITICAL",
            "TomTom yol kapanmasi bildiriyor.",
            "Rota hesaplamasinda bu yolu kullanma."
        )

    density_status = item["status"]

    if density_status == "KRITIK":

        append_event(
            events,
            item,
            timestamp,
            "CRITICAL_TRAFFIC",
            "CRITICAL",
            "Yolda kritik trafik durumu tespit edildi.",
            "Alternatif rota ve trafik mudahalesini degerlendir."
        )

    elif density_status == "YOGUN":

        append_event(
            events,
            item,
            timestamp,
            "HIGH_TRAFFIC",
            "HIGH",
            "Yuksek trafik yogunlugu tespit edildi.",
            "Alternatif guzergah oner."
        )

    risk = item["traffic_risk"]

    if risk is not None and risk >= 75:

        append_event(
            events,
            item,
            timestamp,
            "HIGH_TRAFFIC_RISK",
            "CRITICAL",
            f"TomTom trafik risk puani {risk}/100.",
            "Yol durumunu incele ve alternatif rota hesapla."
        )


def detect_yolo_events(item, timestamp, events):

    if (
        item["yolo_available"]
        and item["yolo_vehicles_per_minute"] >= 60
    ):

        append_event(
            events,
            item,
            timestamp,
            "HIGH_VEHICLE_FLOW",
            "HIGH",
            "YOLO yuksek arac gecis hizi tespit etti.",
            "Kamera verisini ve trafik yogunlugunu incele."
        )


def detect_speed_change_event(
    item,
    old,
    timestamp,
    events
):

    old_speed = safe_float(
        old.get("average_speed")
    )

    speed = item["average_speed"]

    if (
        old_speed is not None
        and old_speed > 0
        and speed < old_speed * 0.5
    ):

        append_event(
            events,
            item,
            timestamp,
            "SUDDEN_SPEED_DROP",
            "HIGH",
            "Ortalama hiz onceki olcume gore yuzde 50'den fazla dustu.",
            "Olası kaza veya trafik engeli icin kontrol yap."
        )


def detect_vehicle_increase_event(
    item,
    old,
    timestamp,
    events
):

    old_vehicles = old.get("vehicle_count")
    new_vehicles = item["vehicle_count"]

    if (
        isinstance(old_vehicles, int)
        and not isinstance(old_vehicles, bool)
        and old_vehicles > 0
        and new_vehicles >= old_vehicles * 1.5
    ):

        append_event(
            events,
            item,
            timestamp,
            "SUDDEN_TRAFFIC_INCREASE",
            "HIGH",
            "Tahmini arac sayisi onceki olcume gore yuzde 50 artti.",
            "Yogunluk artisini incele ve alternatif rota degerlendir."
        )


def detect_previous_data_events(
    item,
    old,
    timestamp,
    events
):

    detect_speed_change_event(
        item,
        old,
        timestamp,
        events
    )

    detect_vehicle_increase_event(
        item,
        old,
        timestamp,
        events
    )


def detect_road_events(item, previous_data, timestamp):

    events = []

    detect_road_condition_events(
        item,
        timestamp,
        events
    )

    detect_yolo_events(
        item,
        timestamp,
        events
    )

    old = previous_data.get(item["road"])

    if old:
        detect_previous_data_events(
            item,
            old,
            timestamp,
            events
        )

    return events


def detect_events(current_data, previous_data):

    events = []

    timestamp = now_text()

    for item in current_data:

        road_events = detect_road_events(
            item,
            previous_data,
            timestamp
        )

        events.extend(road_events)

    return events


# ============================================================
# EVENT HISTORY
# ============================================================

def load_event_history():

    if not EVENT_PATH.exists():
        return []

    try:

        with open(
            EVENT_PATH,
            "r",
            encoding="utf-8"
        ) as file:

            history = json.load(file)

        return history if isinstance(history, list) else []

    except (OSError, ValueError):
        return []


def save_events(new_events):

    history = load_event_history()

    # Ayni yol ve olay turu icin son kayitla karsilastir.
    recent_keys = set()

    for event in history[-100:]:

        recent_keys.add((
            event.get("road"),
            event.get("event_type")
        ))

    filtered_events = []

    for event in new_events:

        key = (
            event.get("road"),
            event.get("event_type")
        )

        if key not in recent_keys:
            filtered_events.append(event)

    history.extend(filtered_events)

    history = history[-MAX_EVENT_HISTORY:]

    atomic_save_json(
        EVENT_PATH,
        history
    )

    return filtered_events


# ============================================================
# DATA STORAGE
# ============================================================

def save_live_data(data):

    atomic_save_json(
        OUTPUT_PATH,
        data
    )


# ============================================================
# SYSTEM STATUS
# ============================================================

def print_feed_status(data, events):

    print("\n" + "=" * 110)
    print("SMARTFLOW AI | LIVE TRAFFIC CONTROL")
    print("=" * 110)

    tomtom_count = sum(
        item["source"] == "TOMTOM_REAL"
        for item in data
    )

    simulated_count = sum(
        item["source"] == "SIMULATED"
        for item in data
    )

    yolo_count = sum(
        item["yolo_available"]
        for item in data
    )

    print("Izlenen yol      :", len(data))
    print("TomTom gercek    :", tomtom_count)
    print("Simulasyon       :", simulated_count)
    print("YOLO aktif yol   :", yolo_count)
    print("Yeni olay        :", len(events))

    print("-" * 110)

    print(
        "YOL | ARAC | HIZ | SERBEST HIZ | RISK | "
        "DURUM | KAYNAK"
    )

    print("-" * 110)

    for item in data:

        risk = (
            f'{item["traffic_risk"]:.2f}'
            if item["traffic_risk"] is not None
            else "YOK"
        )

        free_speed = (
            f'{item["free_flow_speed"]:.2f}'
            if item["free_flow_speed"] is not None
            else "YOK"
        )

        print(
            f'{item["road"]:3} | '
            f'{item["vehicle_count"]:4} | '
            f'{item["average_speed"]:6.2f} | '
            f'{free_speed:11} | '
            f'{risk:>6} | '
            f'{item["status"]:8} | '
            f'{item["source"]}'
        )

    print("\n========== OLAY MERKEZI ==========")

    if not events:
        print("Yeni trafik olayi tespit edilmedi.")

    for event in events:

        print(
            f'[{event["severity"]}] '
            f'{event["road"]} - '
            f'{event["event_type"]}: '
            f'{event["description"]}'
        )

        print(
            "Oneri:",
            event["recommended_action"]
        )

    print("\nCanli veri:", OUTPUT_PATH)
    print("Olay gecmisi:", EVENT_PATH)


# ============================================================
# MAIN LOOP
# ============================================================

def run_live_feed(interval=60, once=False):

    print("\nSMARTFLOW AI - LIVE DATA INTEGRATION")

    print(
        "TomTom API:",
        "FOUND" if API_KEY else "NOT FOUND"
    )

    print("YOLO kamera yolu:", YOLO_ROAD)

    if not API_KEY:

        print(
            "[WARNING] TomTom API anahtari bulunamadi. "
            "Simulasyon yedegi kullanilacak."
        )

    try:

        while True:

            previous_data = load_previous_data()

            data = generate_live_data()

            new_events = detect_events(
                data,
                previous_data
            )

            save_live_data(data)

            filtered_events = save_events(
                new_events
            )

            print_feed_status(
                data,
                filtered_events
            )

            if once:
                break

            print(
                f"\nSonraki guncelleme "
                f"{interval} saniye sonra."
            )

            time.sleep(interval)

    except KeyboardInterrupt:

        print(
            "\nCanli trafik beslemesi durduruldu."
        )

    finally:

        SESSION.close()


# ============================================================
# ENTRY POINT
# ============================================================

if __name__ == "__main__":

    run_live_feed(
        interval=60,
        once="--once" in sys.argv
    )
