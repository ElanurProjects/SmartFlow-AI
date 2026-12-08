
import json
from pathlib import Path
from datetime import datetime, timezone

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

LIVE_FILE = DATA_DIR / "live_traffic.json"
FUSION_FILE = DATA_DIR / "sensor_fusion.json"
DECISIONS_FILE = DATA_DIR / "traffic_decisions.json"


def read_json(path, default):
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return default


def as_number(value):
    try:
        if value is None or isinstance(value, bool):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def get_live_roads():
    data = read_json(LIVE_FILE, [])
    if isinstance(data, list):
        return {
            item["road"]: item
            for item in data
            if isinstance(item, dict) and item.get("road")
        }
    return {}


def get_fusion_roads():
    data = read_json(FUSION_FILE, {})
    roads = data.get("roads", {}) if isinstance(data, dict) else {}
    return roads if isinstance(roads, dict) else {}


def get_decisions():
    data = read_json(DECISIONS_FILE, [])
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("decisions", data.get("records", []))
    return []


def build_decision_snapshot():
    live = get_live_roads()
    fusion = get_fusion_roads()
    decisions = get_decisions()

    result = {}

    for road in sorted(set(live) | set(fusion)):
        l = live.get(road, {})
        f = fusion.get(road, {})

        if not isinstance(l, dict):
            l = {}
        if not isinstance(f, dict):
            f = {}

        engine = f.get("decision_engine", {})
        if not isinstance(engine, dict):
            engine = {}

        result[road] = {
            "road": road,
            "vehicle_count": l.get("vehicle_count"),
            "vehicle_count_source": l.get(
                "vehicle_count_source",
                "ESTIMATED_BASELINE"
            ),
            "average_speed": as_number(l.get("average_speed")),
            "traffic_source": l.get("source", "UNKNOWN"),
            "traffic_risk": as_number(l.get("traffic_risk")),
            "free_flow_speed": as_number(l.get("free_flow_speed")),
            "confidence": as_number(l.get("confidence")),
            "yolo_available": l.get("yolo_available", False),
            "yolo_passages": l.get("yolo_passages"),
            "yolo_source": l.get("yolo_source"),
            "tomtom_frc": l.get("tomtom_frc"),
            "current_travel_time": l.get("current_travel_time"),
            "free_flow_travel_time": l.get("free_flow_travel_time"),
            "ai_density": as_number(f.get("ai_density")),
            "fusion_score": as_number(f.get("fusion_score")),
            "decision": engine.get("decision"),
            "priority": engine.get("priority"),
            "recommendation": engine.get("recommendation"),
            "timestamp": l.get("timestamp"),
        }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "roads_analyzed": len(result),
        "roads_with_fusion": sum(
            1 for x in result.values()
            if x["fusion_score"] is not None
        ),
        "decision_count": len(decisions),
        "roads": result,
    }


if __name__ == "__main__":
    data = build_decision_snapshot()

    print("=" * 60)
    print("SMARTFLOW AI - DECISION CENTER DATA SERVICE")
    print("=" * 60)
    print("Analiz edilen yol:", data["roads_analyzed"])
    print("Fusion verisi bulunan yol:", data["roads_with_fusion"])
    print("Karar kaydi:", data["decision_count"])

    for road, item in data["roads"].items():
        print(
            f"{road} | AI: {item['ai_density']} | "
            f"Fusion: {item['fusion_score']} | "
            f"TomTom: {item['traffic_source']} | "
            f"Risk: {item['traffic_risk']} | "
            f"Hiz: {item['average_speed']} | "
            f"YOLO: {item['yolo_available']}"
        )

    print("=" * 60)

