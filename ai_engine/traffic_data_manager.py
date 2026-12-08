from pathlib import Path
import os
import tempfile


BASE_DIR = Path(__file__).resolve().parent.parent
PREDICTION_FILE = BASE_DIR / "data" / "ai_prediction.txt"

EXPECTED_ROADS = tuple(f"R{i}" for i in range(1, 8))


class TrafficDataError(Exception):
    """Traffic prediction data validation error."""
    pass


class TrafficDataManager:

    LOW = "DUSUK"
    MEDIUM = "ORTA"
    HIGH = "YUKSEK"
    CRITICAL = "KRITIK"

    @staticmethod
    def validate_risk(value):
        try:
            risk = float(value)
        except (ValueError, TypeError):
            raise TrafficDataError(
                f"Gecersiz risk degeri: {value}"
            )

        if not 0 <= risk <= 100:
            raise TrafficDataError(
                f"Risk 0-100 araliginda olmali: {risk}"
            )

        return risk

    @staticmethod
    def assembly_input(risk):
        risk = TrafficDataManager.validate_risk(risk)
        return int(risk + 0.5)

    @staticmethod
    def classify_risk(risk):
        risk = TrafficDataManager.validate_risk(risk)

        if risk < 30:
            return TrafficDataManager.LOW
        elif risk < 60:
            return TrafficDataManager.MEDIUM
        elif risk < 80:
            return TrafficDataManager.HIGH
        else:
            return TrafficDataManager.CRITICAL

    @staticmethod
    def get_risk_info(risk):
        raw_risk = TrafficDataManager.validate_risk(risk)
        integer_risk = TrafficDataManager.assembly_input(raw_risk)

        return {
            "value": raw_risk,
            "assembly_input": integer_risk,
            "category": TrafficDataManager.classify_risk(raw_risk),
            "rounding_applied": raw_risk != float(integer_risk)
        }

    @staticmethod
    def _ensure_all_roads(roads_present):
        missing = [
            road for road in EXPECTED_ROADS
            if road not in roads_present
        ]

        if missing:
            raise TrafficDataError(
                "Eksik yol tahminleri: " + ", ".join(missing)
            )

    @staticmethod
    def load_predictions(path=None, require_all=True):
        file_path = Path(path) if path else PREDICTION_FILE

        if not file_path.is_file():
            raise TrafficDataError(
                f"Tahmin dosyasi bulunamadi: {file_path}"
            )

        predictions = {}

        try:
            with file_path.open("r", encoding="utf-8") as file:
                for line_number, line in enumerate(file, start=1):
                    line = line.strip()

                    if not line:
                        continue

                    parts = line.split(";")

                    if len(parts) != 2:
                        raise TrafficDataError(
                            f"{line_number}. satir hatali."
                        )

                    road_id = parts[0].strip().upper()

                    if road_id not in EXPECTED_ROADS:
                        raise TrafficDataError(
                            f"Desteklenmeyen yol: {road_id}"
                        )

                    if road_id in predictions:
                        raise TrafficDataError(
                            f"Tekrarlanan yol kaydi: {road_id}"
                        )

                    predictions[road_id] = (
                        TrafficDataManager.validate_risk(
                            parts[1].strip()
                        )
                    )

        except UnicodeDecodeError as error:
            raise TrafficDataError(
                "Tahmin dosyasi UTF-8 formatinda okunamadi."
            ) from error
        except OSError as error:
            raise TrafficDataError(
                f"Tahmin dosyasi okunamadi: {error}"
            ) from error

        if require_all:
            TrafficDataManager._ensure_all_roads(predictions)

        return predictions

    @staticmethod
    def save_predictions(predictions, path=None):
        if not isinstance(predictions, dict):
            raise TrafficDataError(
                "Tahmin verisi sozluk formatinda olmali."
            )

        validated = {}

        for road_id, risk in predictions.items():
            road_id = str(road_id).strip().upper()

            if road_id not in EXPECTED_ROADS:
                raise TrafficDataError(
                    f"Desteklenmeyen yol: {road_id}"
                )

            if road_id in validated:
                raise TrafficDataError(
                    f"Tekrarlanan yol: {road_id}"
                )

            validated[road_id] = (
                TrafficDataManager.validate_risk(risk)
            )

        TrafficDataManager._ensure_all_roads(validated)

        file_path = Path(path) if path else PREDICTION_FILE

        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)

            content = "".join(
                f"{road};{validated[road]:.2f}\n"
                for road in EXPECTED_ROADS
            )

            temp_path = None

            try:
                with tempfile.NamedTemporaryFile(
                    mode="w",
                    encoding="utf-8",
                    newline="",
                    dir=file_path.parent,
                    delete=False
                ) as temp_file:
                    temp_file.write(content)
                    temp_path = Path(temp_file.name)

                os.replace(temp_path, file_path)
                temp_path = None

            finally:
                if temp_path and temp_path.exists():
                    temp_path.unlink()

        except OSError as error:
            raise TrafficDataError(
                f"Tahmin dosyasi kaydedilemedi: {error}"
            ) from error

    @staticmethod
    def get_summary(predictions):
        if not isinstance(predictions, dict):
            raise TrafficDataError(
                "Ozet icin tahmin verisi sozluk formatinda olmali."
            )

        validated = {}

        for road_id, risk in predictions.items():
            road_id = str(road_id).strip().upper()

            if road_id not in EXPECTED_ROADS:
                raise TrafficDataError(
                    f"Desteklenmeyen yol: {road_id}"
                )

            validated[road_id] = (
                TrafficDataManager.validate_risk(risk)
            )

        values = list(validated.values())

        counts = {
            TrafficDataManager.LOW: 0,
            TrafficDataManager.MEDIUM: 0,
            TrafficDataManager.HIGH: 0,
            TrafficDataManager.CRITICAL: 0
        }

        for risk in values:
            category = TrafficDataManager.classify_risk(risk)
            counts[category] += 1

        return {
            "road_count": len(values),
            "average_risk": sum(values) / len(values) if values else 0,
            "maximum_risk": max(values) if values else 0,
            "minimum_risk": min(values) if values else 0,
            "low_count": counts[TrafficDataManager.LOW],
            "medium_count": counts[TrafficDataManager.MEDIUM],
            "high_count": counts[TrafficDataManager.HIGH],
            "critical_count": counts[TrafficDataManager.CRITICAL]
        }

    @staticmethod
    def get_risk_thresholds():
        return {
            TrafficDataManager.LOW: (0, 29),
            TrafficDataManager.MEDIUM: (30, 59),
            TrafficDataManager.HIGH: (60, 79),
            TrafficDataManager.CRITICAL: (80, 100)
        }


