
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from sklearn.ensemble import IsolationForest


# =========================================================
# IMPORT AYARLARI
# =========================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
AI_ENGINE_DIR = PROJECT_ROOT / "ai_engine"

if str(AI_ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(AI_ENGINE_DIR))

import traffic_decision_engine as engine


# =========================================================
# JSON_SAFE TESTLERİ
# =========================================================

def test_json_safe_numpy_integer():
    result = engine.json_safe(np.int64(25))

    assert result == 25
    assert isinstance(result, int)


def test_json_safe_numpy_float():
    result = engine.json_safe(np.float64(12.5))

    assert result == 12.5


def test_json_safe_numpy_boolean():
    result = engine.json_safe(np.bool_(True))

    assert result is True


def test_json_safe_nan():
    result = engine.json_safe(float("nan"))

    assert result is None


def test_json_safe_positive_infinity():
    result = engine.json_safe(float("inf"))

    assert result is None


def test_json_safe_negative_infinity():
    result = engine.json_safe(float("-inf"))

    assert result is None


def test_json_safe_nested_dictionary():
    data = {
        "vehicle_count": np.int64(100),
        "density": np.float64(75.5),
        "nested": {
            "active": np.bool_(True)
        }
    }

    result = engine.json_safe(data)

    assert result["vehicle_count"] == 100
    assert result["density"] == 75.5
    assert result["nested"]["active"] is True


def test_json_safe_tuple():
    result = engine.json_safe((1, 2, np.int64(3)))

    assert result == [1, 2, 3]


def test_json_safe_list():
    result = engine.json_safe([
        np.int64(10),
        np.float64(20.5),
        float("nan")
    ])

    assert result == [10, 20.5, None]


def test_json_safe_dictionary_keys():
    result = engine.json_safe({
        1: "one",
        2: "two"
    })

    assert result == {
        "1": "one",
        "2": "two"
    }


# =========================================================
# SAVE_JSON_SAFELY TESTLERİ
# =========================================================

def test_save_json_safely_creates_file(tmp_path):
    file_path = tmp_path / "test.json"

    data = {
        "road": "R1",
        "density": 75
    }

    engine.save_json_safely(file_path, data)

    assert file_path.exists()

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert result == data


def test_save_json_safely_creates_parent_directories(tmp_path):
    file_path = tmp_path / "nested" / "folder" / "test.json"

    engine.save_json_safely(
        file_path,
        {"status": "active"}
    )

    assert file_path.exists()


def test_save_json_safely_converts_numpy_values(tmp_path):
    file_path = tmp_path / "numpy.json"

    data = {
        "count": np.int64(150),
        "density": np.float64(65.5)
    }

    engine.save_json_safely(file_path, data)

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert result["count"] == 150
    assert result["density"] == 65.5


def test_save_json_safely_rejects_unsupported_object(tmp_path):
    file_path = tmp_path / "invalid.json"

    with pytest.raises(TypeError):
        engine.save_json_safely(
            file_path,
            {"unsupported": object()}
        )


def test_save_json_safely_does_not_write_nan(tmp_path):
    file_path = tmp_path / "safe.json"

    engine.save_json_safely(
        file_path,
        {"value": float("nan")}
    )

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert result["value"] is None


# =========================================================
# DETERMINE_DECISION TESTLERİ
# =========================================================

@pytest.mark.parametrize(
    "density",
    [
        0,
        10,
        29.99,
        30,
        45,
        59.99,
        60,
        70,
        79.99,
        80,
        100
    ]
)
def test_determine_decision_returns_expected_structure(density):
    result = engine.determine_decision(density)

    assert isinstance(result, dict)

    assert "decision" in result
    assert "priority" in result
    assert "action" in result
    assert "signal" in result
    assert "monitoring" in result


def test_determine_decision_normal_traffic():
    result = engine.determine_decision(10)

    assert result["decision"] is not None
    assert result["priority"] is not None
    assert result["action"] is not None
    assert result["signal"] is not None
    assert result["monitoring"] is not None


def test_determine_decision_critical_traffic():
    result = engine.determine_decision(90)

    assert result["decision"] is not None
    assert result["priority"] is not None
    assert result["action"] is not None


def test_determine_decision_threshold_boundaries():
    normal = engine.determine_decision(29.99)
    medium = engine.determine_decision(30)

    high = engine.determine_decision(59.99)
    higher = engine.determine_decision(60)

    critical = engine.determine_decision(79.99)
    critical_boundary = engine.determine_decision(80)

    assert normal["decision"] != medium["decision"]
    assert high["decision"] != higher["decision"]
    assert critical["decision"] != critical_boundary["decision"]


# =========================================================
# DETECT_ANOMALY TESTLERİ
# =========================================================

class FakeAnomalyModel:

    def __init__(self, prediction):
        self.prediction = prediction
        self.received_data = None

    def predict(self, data):
        self.received_data = data
        return np.array([self.prediction])


def test_detect_anomaly_returns_true():
    model = FakeAnomalyModel(-1)

    result = engine.detect_anomaly(
        model,
        ["vehicle_count", "average_speed"],
        100,
        30,
        12,
        "R1"
    )

    assert result is True


def test_detect_anomaly_returns_false():
    model = FakeAnomalyModel(1)

    result = engine.detect_anomaly(
        model,
        ["vehicle_count", "average_speed"],
        100,
        30,
        12,
        "R1"
    )

    assert result is False


def test_detect_anomaly_creates_feature_data():
    model = FakeAnomalyModel(1)

    engine.detect_anomaly(
        model,
        ["vehicle_count", "average_speed"],
        150,
        40,
        12,
        "R1"
    )

    assert model.received_data is not None
    assert len(model.received_data) == 1


def test_detect_anomaly_uses_time_features():
    model = FakeAnomalyModel(1)

    engine.detect_anomaly(
        model,
        [
            "vehicle_count",
            "average_speed",
            "hour_sin",
            "hour_cos"
        ],
        100,
        30,
        12,
        "R1"
    )

    columns = model.received_data.columns

    assert "hour_sin" in columns
    assert "hour_cos" in columns


def test_detect_anomaly_uses_road_features():
    model = FakeAnomalyModel(1)

    engine.detect_anomaly(
        model,
        [
            "vehicle_count",
            "average_speed",
            "road_id_R3"
        ],
        100,
        30,
        12,
        "R3"
    )

    columns = model.received_data.columns

    assert "road_id_R3" in columns
    assert model.received_data.iloc[0]["road_id_R3"] == 1


# =========================================================
# TRAIN_ANOMALY_MODEL TESTLERİ
# =========================================================

def test_train_anomaly_model(monkeypatch):
    data = pd.DataFrame({
        "vehicle_count": [100, 120, 150, 180, 200],
        "average_speed": [40, 35, 30, 25, 20],
        "density": [20, 30, 40, 60, 80],
        "hour": [8, 9, 10, 11, 12]
    })

    monkeypatch.setattr(
        engine,
        "load_data",
        lambda: data
    )

    model = engine.train_anomaly_model(
        ["vehicle_count", "average_speed"]
    )

    assert isinstance(model, IsolationForest)


def test_train_anomaly_model_fits_data(monkeypatch):
    data = pd.DataFrame({
        "vehicle_count": [100, 120, 150, 180, 200],
        "average_speed": [40, 35, 30, 25, 20],
        "density": [20, 30, 40, 60, 80],
        "hour": [8, 9, 10, 11, 12]
    })

    monkeypatch.setattr(
        engine,
        "load_data",
        lambda: data
    )

    model = engine.train_anomaly_model(
        ["vehicle_count", "average_speed"]
    )

    assert hasattr(model, "estimators_")
    assert len(model.estimators_) > 0


# =========================================================
# SAVE_DECISION TESTLERİ
# =========================================================

def test_save_decision_creates_record_file(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "decisions.json"

    monkeypatch.setattr(
        engine,
        "DECISION_FILE",
        file_path
    )

    record = {
        "road": "R1",
        "density": 75
    }

    engine.save_decision(record)

    assert file_path.exists()

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert len(result) == 1
    assert result[0]["road"] == "R1"


def test_save_decision_appends_records(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "decisions.json"

    monkeypatch.setattr(
        engine,
        "DECISION_FILE",
        file_path
    )

    engine.save_decision({"road": "R1"})
    engine.save_decision({"road": "R2"})

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert len(result) == 2
    assert result[0]["road"] == "R1"
    assert result[1]["road"] == "R2"


def test_save_decision_limits_records_to_1000(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "decisions.json"

    existing = [
        {"number": index}
        for index in range(1000)
    ]

    file_path.write_text(
        json.dumps(existing),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        engine,
        "DECISION_FILE",
        file_path
    )

    engine.save_decision({"number": 1000})

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert len(result) == 1000
    assert result[-1]["number"] == 1000


def test_save_decision_recovers_from_invalid_json(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "decisions.json"

    file_path.write_text(
        "{invalid json",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        engine,
        "DECISION_FILE",
        file_path
    )

    engine.save_decision({"road": "R4"})

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert len(result) == 1
    assert result[0]["road"] == "R4"


# =========================================================
# UPDATE_SENSOR_FUSION TESTLERİ
# =========================================================

def test_update_sensor_fusion_success(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "sensor_fusion.json"

    initial_data = {
        "roads": {
            "R1": {},
            "R2": {}
        }
    }

    file_path.write_text(
        json.dumps(initial_data),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        engine,
        "FUSION_FILE",
        file_path
    )

    engine.update_sensor_fusion(
        "R1",
        75.5,
        "HIGH",
        "ACIL"
    )

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    decision = result["roads"]["R1"]["decision_engine"]

    assert decision["ai_density"] == 75.5
    assert decision["decision"] == "HIGH"
    assert decision["priority"] == "ACIL"
    assert "timestamp" in decision


def test_update_sensor_fusion_missing_file(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "missing.json"

    monkeypatch.setattr(
        engine,
        "FUSION_FILE",
        file_path
    )

    engine.update_sensor_fusion(
        "R1",
        50,
        "MEDIUM",
        "NORMAL"
    )

    assert not file_path.exists()


def test_update_sensor_fusion_unknown_road(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "sensor_fusion.json"

    file_path.write_text(
        json.dumps({
            "roads": {
                "R1": {}
            }
        }),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        engine,
        "FUSION_FILE",
        file_path
    )

    engine.update_sensor_fusion(
        "R7",
        50,
        "MEDIUM",
        "NORMAL"
    )

    with file_path.open("r", encoding="utf-8") as file:
        result = json.load(file)

    assert "R7" not in result["roads"]


def test_update_sensor_fusion_invalid_json(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "sensor_fusion.json"

    file_path.write_text(
        "{invalid json",
        encoding="utf-8"
    )

    monkeypatch.setattr(
        engine,
        "FUSION_FILE",
        file_path
    )

    engine.update_sensor_fusion(
        "R1",
        50,
        "MEDIUM",
        "NORMAL"
    )

    assert file_path.exists()


def test_update_sensor_fusion_invalid_structure(
    monkeypatch,
    tmp_path
):
    file_path = tmp_path / "sensor_fusion.json"

    file_path.write_text(
        json.dumps([]),
        encoding="utf-8"
    )

    monkeypatch.setattr(
        engine,
        "FUSION_FILE",
        file_path
    )

    engine.update_sensor_fusion(
        "R1",
        50,
        "MEDIUM",
        "NORMAL"
    )

    assert file_path.exists()


# =========================================================
# MAIN FUNCTION TEST YARDIMCISI
# =========================================================

def prepare_main_test(
    monkeypatch,
    inputs,
    density=75.0,
    anomaly=False
):
    saved_decisions = []
    fusion_updates = []

    input_values = iter(inputs)

    monkeypatch.setattr(
        "builtins.input",
        lambda *args: next(input_values)
    )

    monkeypatch.setattr(
        engine,
        "train_model",
        lambda: ("fake_model", ["vehicle_count", "average_speed"])
    )

    monkeypatch.setattr(
        engine,
        "train_anomaly_model",
        lambda columns: "fake_anomaly_model"
    )

    monkeypatch.setattr(
        engine,
        "predict_density",
        lambda *args: density
    )

    monkeypatch.setattr(
        engine,
        "detect_anomaly",
        lambda *args: anomaly
    )

    monkeypatch.setattr(
        engine,
        "classify_traffic",
        lambda value: "TEST TRAFIK DURUMU"
    )

    monkeypatch.setattr(
        engine,
        "save_decision",
        lambda record: saved_decisions.append(record)
    )

    monkeypatch.setattr(
        engine,
        "update_sensor_fusion",
        lambda *args: fusion_updates.append(args)
    )

    return saved_decisions, fusion_updates


# =========================================================
# MAIN SUCCESS TESTLERİ
# =========================================================

def test_main_completes_successfully(
    monkeypatch,
    capsys
):
    saved_decisions, fusion_updates = prepare_main_test(
        monkeypatch,
        ["120", "35", "18", "R2"],
        density=75.0,
        anomaly=False
    )

    engine.main()

    output = capsys.readouterr().out

    assert len(saved_decisions) == 1
    assert len(fusion_updates) == 1
    assert "HATA:" not in output


def test_main_saves_selected_road(
    monkeypatch
):
    saved_decisions, _ = prepare_main_test(
        monkeypatch,
        ["120", "35", "18", "R2"]
    )

    engine.main()

    assert len(saved_decisions) == 1
    assert saved_decisions[0]["road"] == "R2"


def test_main_detects_anomaly(
    monkeypatch
):
    saved_decisions, _ = prepare_main_test(
        monkeypatch,
        ["100", "40", "12", "R3"],
        density=50.0,
        anomaly=True
    )

    engine.main()

    assert len(saved_decisions) == 1

    record = saved_decisions[0]

    assert record["anomaly_detected"] is True


def test_main_handles_normal_prediction(
    monkeypatch
):
    saved_decisions, _ = prepare_main_test(
        monkeypatch,
        ["100", "40", "12", "R1"],
        density=50.0,
        anomaly=False
    )

    engine.main()

    record = saved_decisions[0]

    assert record["anomaly_detected"] is False


# =========================================================
# MAIN INPUT VALIDATION TESTLERİ
# =========================================================

@pytest.mark.parametrize(
    "inputs",
    [
        ["-1", "40", "12", "R1"],
        ["100", "-5", "12", "R1"],
        ["100", "40", "24", "R1"],
        ["100", "40", "12", "R8"],
        ["abc", "40", "12", "R1"],
        ["100", "nan", "12", "R1"],
        ["100", "inf", "12", "R1"]
    ]
)
def test_main_rejects_invalid_inputs(
    monkeypatch,
    capsys,
    inputs
):
    saved_decisions, fusion_updates = prepare_main_test(
        monkeypatch,
        inputs
    )

    engine.main()

    output = capsys.readouterr().out

    assert "HATA:" in output
    assert saved_decisions == []
    assert fusion_updates == []


# =========================================================
# MAIN AI PREDICTION VALIDATION TESTLERİ
# =========================================================

@pytest.mark.parametrize(
    "density",
    [
        float("nan"),
        float("inf"),
        float("-inf")
    ]
)
def test_main_rejects_non_finite_density(
    monkeypatch,
    capsys,
    density
):
    saved_decisions, fusion_updates = prepare_main_test(
        monkeypatch,
        ["100", "40", "12", "R1"],
        density=density
    )

    engine.main()

    output = capsys.readouterr().out

    assert "AI tahmini gecerli degil!" in output
    assert saved_decisions == []
    assert fusion_updates == []


def test_main_limits_density_to_100(
    monkeypatch
):
    saved_decisions, _ = prepare_main_test(
        monkeypatch,
        ["100", "40", "12", "R1"],
        density=125.0
    )

    engine.main()

    record = saved_decisions[0]

    assert record["predicted_density"] == 100.0


def test_main_limits_negative_density_to_zero(
    monkeypatch
):
    saved_decisions, _ = prepare_main_test(
        monkeypatch,
        ["100", "40", "12", "R1"],
        density=-15.0
    )

    engine.main()

    record = saved_decisions[0]

    assert record["predicted_density"] == 0.0


# =========================================================
# MAIN MODEL ERROR TESTLERİ
# =========================================================

def test_main_handles_model_training_error(
    monkeypatch,
    capsys
):
    def raise_training_error():
        raise RuntimeError("Model training failed")

    monkeypatch.setattr(
        engine,
        "train_model",
        raise_training_error
    )

    engine.main()

    output = capsys.readouterr().out

    assert "HATA:" in output
    assert "Model training failed" in output


def test_main_handles_anomaly_model_error(
    monkeypatch,
    capsys
):
    monkeypatch.setattr(
        engine,
        "train_model",
        lambda: ("fake_model", ["features"])
    )

    def raise_anomaly_error(columns):
        raise RuntimeError("Anomaly model failed")

    monkeypatch.setattr(
        engine,
        "train_anomaly_model",
        raise_anomaly_error
    )

    engine.main()

    output = capsys.readouterr().out

    assert "HATA:" in output
    assert "Anomaly model failed" in output


# =========================================================
# MAIN PREDICTION ERROR TESTİ
# =========================================================

def test_main_handles_prediction_error(
    monkeypatch,
    capsys
):
    saved_decisions, fusion_updates = prepare_main_test(
        monkeypatch,
        ["100", "40", "12", "R1"]
    )

    def raise_prediction_error(*args):
        raise RuntimeError("Prediction failed")

    monkeypatch.setattr(
        engine,
        "predict_density",
        raise_prediction_error
    )

    engine.main()

    output = capsys.readouterr().out

    assert "HATA:" in output
    assert "Prediction failed" in output
    assert saved_decisions == []
    assert fusion_updates == []
