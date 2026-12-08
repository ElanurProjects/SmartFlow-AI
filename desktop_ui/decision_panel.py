
import sys
import json
from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QComboBox, QPushButton, QGridLayout,
    QListWidget, QListWidgetItem
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

PREDICTION_PATH = DATA_DIR / "ai_prediction.txt"
DECISION_HISTORY_PATH = DATA_DIR / "decision_center_history.json"

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ai_engine.decision_center_service import build_decision_snapshot
from ai_engine.decision_route_service import calculate_alternative_route
from ai_engine.traffic_data_manager import TrafficDataManager, TrafficDataError


# ==================================================
# THEME
# ==================================================

BG = "#07111f"
PANEL = "#0d1b2c"
BORDER = "#1b344b"
CYAN = "#32c5f4"
GREEN = "#25d69a"
ORANGE = "#f6ad45"
RED = "#ff5d70"
PURPLE = "#a78bfa"
TEXT = "#e7f2fc"
MUTED = "#8299ad"


# ==================================================
# DECISION PANEL
# ==================================================

class DecisionPanel(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.predictions = {}
        self.sensor_snapshot = {}
        self.decision_history = []
        self.generated_count = 0
        self.source_decision_count = 0

        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: Segoe UI;
            }}

            QComboBox, QListWidget {{
                background: #091727;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 6px;
                padding: 7px;
            }}

            QPushButton {{
                background: #142b40;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 6px;
                padding: 9px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: #1b405d;
                border-color: {CYAN};
            }}
        """)

        self.build_ui()

        self.decision_history = self.load_decision_history()
        self.generated_count = len(self.decision_history)

        for record in self.decision_history[:20]:
            self.history_list.addItem(
                f"{record.get('time', '--')} | "
                f"{record.get('road', '--')} | "
                f"{record.get('risk', '--')} | "
                f"{record.get('action', '--')}"
            )

        self.load_predictions()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.load_predictions)
        self.refresh_timer.start(5000)

    # ==================================================
    # BUILD UI
    # ==================================================

    def build_ui(self):

        root = QVBoxLayout(self)
        root.setContentsMargins(15, 12, 15, 12)
        root.setSpacing(12)

        # HEADER

        header = QHBoxLayout()

        heading = QLabel("INTELLIGENT DECISION CENTER")
        heading.setStyleSheet(
            f"color: {CYAN}; font-size: 19px; font-weight: bold;"
        )

        self.status_label = QLabel(" INITIALIZING ")
        self.set_status_style(ORANGE)

        header.addWidget(heading)
        header.addStretch()
        header.addWidget(self.status_label)

        root.addLayout(header)

        subtitle = QLabel(
            "AI-assisted risk assessment / intervention priority / decision support"
        )
        subtitle.setStyleSheet(f"color: {MUTED}; font-size: 10px;")
        root.addWidget(subtitle)

        # KPI CARDS

        kpis = QGridLayout()
        kpis.setSpacing(10)

        self.road_metric = self.create_metric(
            "ROADS ANALYZED", "0", CYAN
        )
        self.high_metric = self.create_metric(
            "HIGH PRIORITY", "0", RED
        )
        self.medium_metric = self.create_metric(
            "PREVENTIVE", "0", ORANGE
        )
        self.decision_metric = self.create_metric(
            "DECISIONS GENERATED", "0", PURPLE
        )

        for index, card in enumerate([
            self.road_metric,
            self.high_metric,
            self.medium_metric,
            self.decision_metric
        ]):
            kpis.addWidget(card, 0, index)

        root.addLayout(kpis)

        # MAIN CONTENT

        content = QHBoxLayout()
        content.setSpacing(13)

        # PRIORITY MATRIX

        priority_frame = self.create_panel()
        priority_layout = QVBoxLayout(priority_frame)
        priority_layout.setContentsMargins(15, 14, 15, 14)

        priority_title = QLabel("ROAD PRIORITY MATRIX")
        priority_title.setStyleSheet(
            f"color: {CYAN}; font-size: 12px; font-weight: bold;"
        )
        priority_layout.addWidget(priority_title)

        priority_description = QLabel(
            "Roads ranked by sensor fusion risk score"
        )
        priority_description.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )
        priority_layout.addWidget(priority_description)

        self.priority_list = QListWidget()
        priority_layout.addWidget(self.priority_list)

        self.load_button = QPushButton("REFRESH SENSOR DATA")
        self.load_button.clicked.connect(self.load_predictions)
        priority_layout.addWidget(self.load_button)

        content.addWidget(priority_frame, 3)

        # DECISION GENERATOR

        decision_frame = self.create_panel()
        decision_layout = QVBoxLayout(decision_frame)
        decision_layout.setContentsMargins(17, 15, 17, 15)
        decision_layout.setSpacing(9)

        decision_heading = QLabel("DECISION GENERATOR")
        decision_heading.setStyleSheet(
            f"color: {PURPLE}; font-size: 12px; font-weight: bold;"
        )
        decision_layout.addWidget(decision_heading)

        decision_layout.addWidget(self.field_label("SELECT ROAD"))

        self.road_select = QComboBox()
        self.road_select.addItems([
            "R1", "R2", "R3", "R4", "R5", "R6", "R7"
        ])
        decision_layout.addWidget(self.road_select)

        decision_layout.addWidget(self.field_label("RISK LEVEL"))

        self.risk_select = QComboBox()
        self.risk_select.addItems([
            "Low", "Medium", "High", "Critical"
        ])
        decision_layout.addWidget(self.risk_select)

        self.auto_button = QPushButton("USE SENSOR FUSION RESULT")
        self.auto_button.clicked.connect(self.use_ai_prediction)
        decision_layout.addWidget(self.auto_button)

        self.generate_button = QPushButton("GENERATE DECISION")
        self.generate_button.clicked.connect(self.generate_decision)
        decision_layout.addWidget(self.generate_button)

        decision_layout.addStretch()
        content.addWidget(decision_frame, 2)

        root.addLayout(content, 3)

        # SENSOR DETAILS

        sensor_frame = self.create_panel()
        sensor_layout = QGridLayout(sensor_frame)
        sensor_layout.setContentsMargins(15, 12, 15, 12)

        sensor_title = QLabel("SELECTED ROAD | SENSOR DETAILS")
        sensor_title.setStyleSheet(
            f"color: {CYAN}; font-size: 11px; font-weight: bold;"
        )
        sensor_layout.addWidget(sensor_title, 0, 0, 1, 4)

        self.ai_sensor_label = QLabel("AI PREDICTION: --")
        self.tomtom_sensor_label = QLabel("TOMTOM: --")
        self.yolo_sensor_label = QLabel("YOLO: --")
        self.fusion_sensor_label = QLabel("FUSION SCORE: --")

        for index, label in enumerate([
            self.ai_sensor_label,
            self.tomtom_sensor_label,
            self.yolo_sensor_label,
            self.fusion_sensor_label
        ]):
            label.setStyleSheet(f"color: {TEXT}; font-size: 10px;")
            sensor_layout.addWidget(label, 1, index)

        root.addWidget(sensor_frame)

        # DECISION OUTPUT

        result_frame = self.create_panel()
        result_layout = QVBoxLayout(result_frame)
        result_layout.setContentsMargins(17, 14, 17, 14)

        result_header = QHBoxLayout()

        result_section = QLabel("DECISION OUTPUT")
        result_section.setStyleSheet(
            f"color: {CYAN}; font-size: 12px; font-weight: bold;"
        )

        self.result_badge = QLabel("AWAITING INPUT")
        self.result_badge.setStyleSheet(f"color: {MUTED};")

        result_header.addWidget(result_section)
        result_header.addStretch()
        result_header.addWidget(self.result_badge)

        result_layout.addLayout(result_header)

        self.result_title = QLabel("NO DECISION GENERATED")
        self.result_title.setStyleSheet(
            f"font-size: 19px; font-weight: bold; color: {TEXT};"
        )
        result_layout.addWidget(self.result_title)

        self.result_text = QLabel(
            "Select a road and generate a decision."
        )
        self.result_text.setWordWrap(True)
        self.result_text.setStyleSheet(
            f"color: {MUTED}; font-size: 11px;"
        )
        result_layout.addWidget(self.result_text)

        root.addWidget(result_frame, 2)

        # ==================================================
        # AI ROUTE OPTIMIZER
        # ==================================================

        route_frame = self.create_panel()
        route_layout = QVBoxLayout(route_frame)
        route_layout.setContentsMargins(17, 14, 17, 14)
        route_layout.setSpacing(10)

        route_title = QLabel("AI ALTERNATIVE ROUTE OPTIMIZER")
        route_title.setStyleSheet(
            f"color: {PURPLE}; font-size: 12px; font-weight: bold;"
        )
        route_layout.addWidget(route_title)

        route_controls = QHBoxLayout()

        route_controls.addWidget(self.field_label("START"))

        self.route_start = QComboBox()
        self.route_start.addItems([
            "A - KADIKOY",
            "B - ACIBADEM",
            "C - USKUDAR",
            "D - ATASEHIR",
            "E - KOZYATAGI"
        ])
        route_controls.addWidget(self.route_start)

        route_controls.addWidget(self.field_label("TARGET"))

        self.route_target = QComboBox()
        self.route_target.addItems([
            "A - KADIKOY",
            "B - ACIBADEM",
            "C - USKUDAR",
            "D - ATASEHIR",
            "E - KOZYATAGI"
        ])
        self.route_target.setCurrentIndex(4)
        route_controls.addWidget(self.route_target)

        self.route_button = QPushButton("CALCULATE AI ROUTE")
        self.route_button.clicked.connect(self.calculate_route)
        route_controls.addWidget(self.route_button)

        route_layout.addLayout(route_controls)

        self.route_result_label = QLabel(
            "Select start and target locations."
        )
        self.route_result_label.setWordWrap(True)
        self.route_result_label.setStyleSheet(
            f"color: {MUTED}; font-size: 11px;"
        )
        route_layout.addWidget(self.route_result_label)

        root.addWidget(route_frame)

        # HISTORY

        history_frame = self.create_panel()
        history_layout = QVBoxLayout(history_frame)
        history_layout.setContentsMargins(15, 12, 15, 12)

        history_title = QLabel("DECISION HISTORY")
        history_title.setStyleSheet(
            f"color: {CYAN}; font-size: 11px; font-weight: bold;"
        )
        history_layout.addWidget(history_title)

        self.history_list = QListWidget()
        self.history_list.setMaximumHeight(95)
        history_layout.addWidget(self.history_list)

        root.addWidget(history_frame, 1)

        self.road_select.currentTextChanged.connect(
            self.update_sensor_details
        )

    # ==================================================
    # UI HELPERS
    # ==================================================

    def create_panel(self):

        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 11px;
            }}
        """)
        return frame

    def create_metric(self, title, value, color):

        card = self.create_panel()
        card.setMinimumHeight(85)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(13, 10, 13, 10)

        heading = QLabel(title)
        heading.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: bold;"
        )

        number = QLabel(value)
        number.setStyleSheet(
            f"color: {color}; font-size: 22px; font-weight: bold;"
        )

        layout.addWidget(heading)
        layout.addWidget(number)

        card.value_label = number
        return card

    def field_label(self, text):

        label = QLabel(text)
        label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: bold;"
        )
        return label

    def set_status_style(self, color):

        self.status_label.setStyleSheet(f"""
            color: {color};
            border: 1px solid {color};
            border-radius: 5px;
            padding: 7px;
            font-size: 9px;
            font-weight: bold;
        """)

    # ==================================================
    # PERSISTENT HISTORY
    # ==================================================

    def load_decision_history(self):

        if not DECISION_HISTORY_PATH.exists():
            return []

        try:
            with open(
                DECISION_HISTORY_PATH, "r", encoding="utf-8"
            ) as file:
                data = json.load(file)

            return data if isinstance(data, list) else []

        except (OSError, json.JSONDecodeError):
            return []

    def save_decision_history(self, record):

        history = self.load_decision_history()
        history.insert(0, record)
        history = history[:500]

        DATA_DIR.mkdir(parents=True, exist_ok=True)
        temp_path = DECISION_HISTORY_PATH.with_suffix(".tmp")

        try:
            with open(temp_path, "w", encoding="utf-8") as file:
                json.dump(
                    history, file, ensure_ascii=False, indent=2
                )

            temp_path.replace(DECISION_HISTORY_PATH)
            return True

        except OSError:
            return False

    # ==================================================
    # DATA HELPERS
    # ==================================================

    def safe_number(self, value):

        if value is None or isinstance(value, bool):
            return None

        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def get_sensor(self, road):
        return self.sensor_snapshot.get(road, {})

    # ==================================================
    # RISK CLASSIFICATION
    # ==================================================

    def classify_risk(self, value):

        if value >= 75:
            return "Critical"
        if value >= 50:
            return "High"
        if value >= 25:
            return "Medium"
        return "Low"

    def get_color(self, risk):

        return {
            "Low": GREEN,
            "Medium": ORANGE,
            "High": RED,
            "Critical": "#ff3b55"
        }.get(risk, CYAN)

    def get_road_risk(self, road):

        sensor = self.get_sensor(road)
        score = self.safe_number(sensor.get("fusion_score"))

        if score is not None:
            return self.classify_risk(score)

        ai_value = self.safe_number(self.predictions.get(road))

        if ai_value is not None:
            return self.classify_risk(ai_value)

        return "Low"

    # ==================================================
    # LOAD DATA
    # ==================================================

    def load_predictions(self):

        if not PREDICTION_PATH.exists():
            self.status_label.setText(" AI FILE NOT FOUND ")
            self.set_status_style(ORANGE)
            return

        try:
            predictions = TrafficDataManager.load_predictions(
                PREDICTION_PATH,
                require_all=True
            )

            snapshot = build_decision_snapshot()
            roads = snapshot.get("roads", {})

            if not isinstance(roads, dict):
                raise ValueError("Invalid road data")

        except (
            TrafficDataError, OSError, ValueError,
            TypeError, KeyError
        ) as error:

            self.status_label.setText(" DATA ERROR ")
            self.set_status_style(RED)
            self.result_text.setText(str(error))
            return

        self.predictions = predictions
        self.sensor_snapshot = roads

        self.source_decision_count = snapshot.get(
            "decision_count", 0
        )

        self.update_priority_matrix()
        self.update_kpis()
        self.update_status()

        current_road = self.road_select.currentText()

        self.road_select.blockSignals(True)
        self.road_select.clear()
        self.road_select.addItems(sorted(predictions.keys()))

        index = self.road_select.findText(current_road)
        if index >= 0:
            self.road_select.setCurrentIndex(index)

        self.road_select.blockSignals(False)
        self.update_sensor_details(self.road_select.currentText())

    # ==================================================
    # PRIORITY MATRIX
    # ==================================================

    def update_priority_matrix(self):

        self.priority_list.clear()

        ranked = sorted(
            self.predictions.items(),
            key=lambda item: (
                self.safe_number(
                    self.get_sensor(item[0]).get("fusion_score")
                )
                if self.safe_number(
                    self.get_sensor(item[0]).get("fusion_score")
                ) is not None
                else float(item[1])
            ),
            reverse=True
        )

        for road, ai_value in ranked:

            sensor = self.get_sensor(road)
            fusion = self.safe_number(sensor.get("fusion_score"))

            if fusion is None:
                fusion = float(ai_value)

            risk = self.get_road_risk(road)

            source = sensor.get("traffic_source", "UNKNOWN")
            yolo = sensor.get("yolo_available", False)

            item = QListWidgetItem(
                f"{road} | FUSION: {fusion:.2f} | "
                f"AI: {float(ai_value):.2f} | "
                f"{risk.upper()} | {source} | "
                f"{'YOLO ACTIVE' if yolo else 'YOLO OFFLINE'}"
            )

            item.setForeground(QColor(self.get_color(risk)))
            self.priority_list.addItem(item)

    # ==================================================
    # KPI
    # ==================================================

    def update_kpis(self):

        high = 0
        medium = 0

        for road in self.predictions:

            risk = self.get_road_risk(road)

            if risk in ("High", "Critical"):
                high += 1
            elif risk == "Medium":
                medium += 1

        self.road_metric.value_label.setText(
            str(len(self.predictions))
        )
        self.high_metric.value_label.setText(str(high))
        self.medium_metric.value_label.setText(str(medium))
        self.decision_metric.value_label.setText(
            str(self.source_decision_count + self.generated_count)
        )

    # ==================================================
    # STATUS
    # ==================================================

    def update_status(self):

        total = len(self.predictions)

        tomtom_count = sum(
            1 for road in self.predictions
            if self.get_sensor(road).get("traffic_source")
            == "TOMTOM_REAL"
        )

        fusion_count = sum(
            1 for road in self.predictions
            if self.safe_number(
                self.get_sensor(road).get("fusion_score")
            ) is not None
        )

        if total == 7 and fusion_count == 7 and tomtom_count == 7:
            self.status_label.setText(
                " TOMTOM + SENSOR FUSION ACTIVE "
            )
            self.set_status_style(GREEN)

        elif fusion_count > 0:
            self.status_label.setText(" PARTIAL SENSOR DATA ")
            self.set_status_style(ORANGE)

        else:
            self.status_label.setText(" AI ONLY MODE ")
            self.set_status_style(ORANGE)

        yolo_count = sum(
            1 for road in self.predictions
            if self.get_sensor(road).get("yolo_available")
        )

        self.status_label.setToolTip(
            f"Roads: {total}\nFusion: {fusion_count}\n"
            f"TomTom REAL: {tomtom_count}\nYOLO active: {yolo_count}"
        )

    # ==================================================
    # SENSOR DETAILS
    # ==================================================

    def update_sensor_details(self, road):

        if not road:
            return

        ai_value = self.safe_number(self.predictions.get(road))
        sensor = self.get_sensor(road)

        fusion = self.safe_number(sensor.get("fusion_score"))
        tomtom = self.safe_number(sensor.get("traffic_risk"))
        speed = self.safe_number(sensor.get("average_speed"))

        if ai_value is not None:
            self.ai_sensor_label.setText(
                f"AI PREDICTION: {ai_value:.2f}/100"
            )
        else:
            self.ai_sensor_label.setText("AI PREDICTION: NO DATA")

        if tomtom is not None:
            speed_text = f"{speed:.1f} km/h" if speed is not None else "--"
            self.tomtom_sensor_label.setText(
                f"TOMTOM: {tomtom:.1f}/100 | {speed_text}"
            )
        else:
            self.tomtom_sensor_label.setText("TOMTOM: NO DATA")

        if sensor.get("yolo_available", False):
            self.yolo_sensor_label.setText(
                f"YOLO: ACTIVE | PASSAGES: {sensor.get('yolo_passages')}"
            )
        else:
            self.yolo_sensor_label.setText(
                "YOLO: CAMERA DATA UNAVAILABLE"
            )

        if fusion is not None:
            self.fusion_sensor_label.setText(
                f"FUSION SCORE: {fusion:.2f}/100"
            )
        else:
            self.fusion_sensor_label.setText("FUSION SCORE: NO DATA")

    # ==================================================
    # AUTO DECISION
    # ==================================================

    def use_ai_prediction(self):

        road = self.road_select.currentText()

        if road not in self.predictions:
            self.result_title.setText("PREDICTION UNAVAILABLE")
            self.result_text.setText(
                "No prediction available for this road."
            )
            return

        self.risk_select.setCurrentText(
            self.get_road_risk(road)
        )

        self.generate_decision()

    # ==================================================
    # GENERATE DECISION
    # ==================================================

    def generate_decision(self):

        road = self.road_select.currentText()

        if not road:
            return

        risk = self.risk_select.currentText()
        sensor = self.get_sensor(road)

        decisions = {
            "Low": (
                "NORMAL TRAFFIC",
                "Maintain normal traffic flow. Continue routine monitoring."
            ),
            "Medium": (
                "PREVENTIVE ACTION",
                "Monitor traffic conditions and prepare alternative routes."
            ),
            "High": (
                "TRAFFIC CONTROL",
                "Prioritize monitoring and evaluate alternative routes."
            ),
            "Critical": (
                "CRITICAL RESPONSE",
                "Escalate operator attention and prioritize alternative route assessment."
            )
        }

        title, action = decisions[risk]

        ai_value = self.safe_number(self.predictions.get(road))
        fusion = self.safe_number(sensor.get("fusion_score"))
        tomtom = self.safe_number(sensor.get("traffic_risk"))
        speed = self.safe_number(sensor.get("average_speed"))

        details = []

        if ai_value is not None:
            details.append(f"AI prediction: {ai_value:.2f}/100")

        if fusion is not None:
            details.append(f"Sensor fusion: {fusion:.2f}/100")

        if tomtom is not None:
            details.append(f"TomTom risk: {tomtom:.2f}/100")

        if speed is not None:
            details.append(f"Average speed: {speed:.1f} km/h")

        details.append(
            "YOLO: ACTIVE"
            if sensor.get("yolo_available")
            else "YOLO: CAMERA DATA UNAVAILABLE"
        )

        color = self.get_color(risk)

        self.result_title.setText(f"{title} | {road}")
        self.result_title.setStyleSheet(
            f"font-size: 19px; font-weight: bold; color: {color};"
        )

        self.result_badge.setText(risk.upper())
        self.result_badge.setStyleSheet(
            f"color: {color}; font-weight: bold;"
        )

        self.result_text.setText(
            f"SELECTED ROAD: {road}\n"
            f"RISK LEVEL: {risk.upper()}\n\n"
            f"SENSOR INFORMATION:\n"
            + "\n".join(details)
            + f"\n\nRECOMMENDED ACTION:\n{action}"
            + "\n\nOperator verification required."
        )

        timestamp = datetime.now().isoformat(timespec="seconds")

        record = {
            "time": timestamp,
            "road": road,
            "risk": risk,
            "action": title,
            "recommendation": action,
            "ai_density": ai_value,
            "fusion_score": fusion,
            "tomtom_risk": tomtom,
            "average_speed": speed,
            "traffic_source": sensor.get("traffic_source", "UNKNOWN"),
            "yolo_available": sensor.get("yolo_available", False),
            "yolo_passages": sensor.get("yolo_passages")
        }

        if self.save_decision_history(record):

            self.decision_history.insert(0, record)
            self.decision_history = self.decision_history[:500]

            self.history_list.insertItem(
                0,
                f"{timestamp[11:19]} | {road} | "
                f"{risk.upper()} | {title}"
            )

            if self.history_list.count() > 20:
                self.history_list.takeItem(20)

            self.generated_count += 1
            self.result_badge.setText(f"{risk.upper()} | SAVED")

        else:
            self.result_badge.setText("SAVE FAILED")

        self.update_kpis()

    # ==================================================
    # AI ROUTE OPTIMIZER
    # ==================================================

    def calculate_route(self):

        start_text = self.route_start.currentText()
        target_text = self.route_target.currentText()

        start = start_text.split(" - ")[0].strip()
        target = target_text.split(" - ")[0].strip()

        if start == target:
            self.route_result_label.setText(
                "Start and target locations must be different."
            )
            self.route_result_label.setStyleSheet(
                f"color: {RED}; font-size: 11px;"
            )
            return

        self.route_button.setEnabled(False)
        self.route_button.setText("CALCULATING...")

        try:

            result = calculate_alternative_route(start, target)

            if not result.get("success"):

                self.route_result_label.setText(
                    "ROUTE CALCULATION FAILED\n"
                    + str(result.get("error", "Unknown error"))
                )

                self.route_result_label.setStyleSheet(
                    f"color: {RED}; font-size: 11px;"
                )
                return

            route = result.get("route", "--")
            roads = result.get("roads", [])
            cost = result.get("cost")

            cost_text = (
                f"{cost:.2f}"
                if isinstance(cost, (int, float))
                else "--"
            )

            self.route_result_label.setText(
                f"AI OPTIMUM ROUTE: {route}\n"
                f"USED ROADS: {', '.join(roads)}\n"
                f"OPTIMIZATION COST: {cost_text}\n"
                f"ENGINE: {result.get('message', 'Dijkstra')}"
            )

            self.route_result_label.setStyleSheet(
                f"color: {GREEN}; font-size: 12px; font-weight: bold;"
            )

            timestamp = datetime.now().isoformat(
                timespec="seconds"
            )

            self.history_list.insertItem(
                0,
                f"{timestamp[11:19]} | ROUTE | "
                f"{start}->{target} | {route}"
            )

            if self.history_list.count() > 20:
                self.history_list.takeItem(20)

        except Exception as error:

            self.route_result_label.setText(
                f"ROUTE ERROR: {error}"
            )
            self.route_result_label.setStyleSheet(
                f"color: {RED}; font-size: 11px;"
            )

        finally:

            self.route_button.setEnabled(True)
            self.route_button.setText("CALCULATE AI ROUTE")



