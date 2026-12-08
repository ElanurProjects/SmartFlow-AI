
import os
import json
import csv
from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QProgressBar, QPushButton
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

LIVE_PATH = os.path.join(DATA_DIR, "live_traffic.json")
PREDICTION_PATH = os.path.join(DATA_DIR, "ai_prediction.txt")
YOLO_PATH = os.path.join(DATA_DIR, "vehicle_count.json")
ROUTE_HISTORY_PATH = os.path.join(DATA_DIR, "route_history.csv")

VEHICLE_TYPES = ["Car", "Motorcycle", "Bus", "Truck"]

RISK_COLORS = {
    "CRITICAL": "#ff5d70",
    "HIGH": "#f6ad45",
    "MEDIUM": "#f6d365",
    "LOW": "#25d69a"
}


class AnalyticsPanel(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setObjectName("AnalyticsPanel")

        self.setStyleSheet("""
            QWidget#AnalyticsPanel {
                background-color: #07111f;
                color: #e5f2ff;
                font-family: Segoe UI;
            }

            QFrame#Panel {
                background-color: #0d1b2c;
                border: 1px solid #1b344d;
                border-radius: 12px;
            }

            QLabel#SectionTitle {
                color: #32c5f4;
                font-size: 15px;
                font-weight: bold;
            }

            QLabel#MainTitle {
                color: #ffffff;
                font-size: 25px;
                font-weight: bold;
            }

            QLabel#Subtitle {
                color: #829bb5;
                font-size: 11px;
            }

            QLabel#MetricValue {
                color: #32c5f4;
                font-size: 27px;
                font-weight: bold;
            }

            QLabel#MetricName {
                color: #91a9c2;
                font-size: 11px;
                font-weight: bold;
            }

            QLabel#SmallText {
                color: #91a9c2;
                font-size: 11px;
            }

            QPushButton {
                background-color: #102239;
                color: #32c5f4;
                border: 1px solid #1b4966;
                border-radius: 7px;
                padding: 8px 15px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #17334f;
            }

            QTableWidget {
                background-color: #0a1726;
                alternate-background-color: #102239;
                color: #dcecff;
                border: 1px solid #1b344d;
                border-radius: 7px;
                gridline-color: #1b344d;
                selection-background-color: #164363;
                selection-color: white;
            }

            QHeaderView::section {
                background-color: #102239;
                color: #32c5f4;
                border: none;
                border-bottom: 1px solid #1b4966;
                padding: 9px;
                font-weight: bold;
            }

            QProgressBar {
                background-color: #172b40;
                border: none;
                border-radius: 4px;
                height: 9px;
                text-align: center;
            }

            QProgressBar::chunk {
                background-color: #32c5f4;
                border-radius: 4px;
            }
        """)

        self.build_ui()
        self.refresh_data()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(5000)

    # -------------------------------------------------
    # UI
    # -------------------------------------------------

    def build_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(24, 20, 24, 20)
        main_layout.setSpacing(16)

        header = QHBoxLayout()
        title_area = QVBoxLayout()

        title = QLabel("TRAFFIC ANALYTICS CENTER")
        title.setObjectName("MainTitle")

        subtitle = QLabel(
            "AI PERFORMANCE  |  LIVE TRAFFIC  |  VEHICLE DETECTION  |  ROUTE ANALYSIS"
        )
        subtitle.setObjectName("Subtitle")

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.refresh_button = QPushButton("↻  REFRESH")
        self.refresh_button.clicked.connect(self.refresh_data)
        header.addWidget(self.refresh_button)

        main_layout.addLayout(header)

        metrics_layout = QGridLayout()
        metrics_layout.setSpacing(12)

        self.metric_values = {}

        metrics = [
            ("roads", "MONITORED ROADS", "0", "#32c5f4"),
            ("average_risk", "AVERAGE AI RISK", "%0", "#f6ad45"),
            ("critical", "CRITICAL ROADS", "0", "#ff5d70"),
            ("vehicles", "YOLO VEHICLES", "0", "#25d69a"),
        ]

        for index, (key, name, value, color) in enumerate(metrics):
            card = self.create_metric_card(name, value, color)

            self.metric_values[key] = card.findChild(
                QLabel, "MetricValue"
            )

            metrics_layout.addWidget(card, 0, index)

        main_layout.addLayout(metrics_layout)

        content_layout = QGridLayout()
        content_layout.setSpacing(14)

        risk_panel = self.create_panel("AI RISK DISTRIBUTION")
        self.risk_rows = {}

        risk_layout = QVBoxLayout()
        risk_layout.setContentsMargins(15, 12, 15, 15)
        risk_layout.setSpacing(13)

        risk_items = [
            ("LOW RISK", "low", "#25d69a"),
            ("MEDIUM RISK", "medium", "#f6d365"),
            ("HIGH RISK", "high", "#f6ad45"),
            ("CRITICAL RISK", "critical", "#ff5d70"),
        ]

        for label_text, key, color in risk_items:
            row = QVBoxLayout()
            top = QHBoxLayout()

            label = QLabel(label_text)
            label.setStyleSheet(
                f"color: {color}; font-weight: bold;"
            )

            count = QLabel("0 roads")
            count.setObjectName("SmallText")

            top.addWidget(label)
            top.addStretch()
            top.addWidget(count)

            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(0)
            progress.setTextVisible(False)

            progress.setStyleSheet(f"""
                QProgressBar {{
                    background-color: #172b40;
                    border: none;
                    border-radius: 4px;
                    height: 10px;
                }}
                QProgressBar::chunk {{
                    background-color: {color};
                    border-radius: 4px;
                }}
            """)

            row.addLayout(top)
            row.addWidget(progress)
            risk_layout.addLayout(row)

            self.risk_rows[key] = {
                "count": count,
                "progress": progress
            }

        risk_panel.layout().addLayout(risk_layout)
        content_layout.addWidget(risk_panel, 0, 0)

        yolo_panel = self.create_panel("YOLO VEHICLE DETECTION")

        yolo_layout = QVBoxLayout()
        yolo_layout.setContentsMargins(15, 12, 15, 15)
        yolo_layout.setSpacing(10)

        self.yolo_total = QLabel("0")
        self.yolo_total.setObjectName("MetricValue")
        self.yolo_total.setAlignment(Qt.AlignmentFlag.AlignCenter)

        yolo_caption = QLabel("TOTAL COUNTED VEHICLES")
        yolo_caption.setObjectName("SmallText")
        yolo_caption.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.yolo_details = {}

        for vehicle_type in VEHICLE_TYPES:
            row = QHBoxLayout()

            name = QLabel(vehicle_type)
            name.setObjectName("SmallText")

            value = QLabel("0")
            value.setStyleSheet(
                "color: #32c5f4; font-weight: bold;"
            )

            row.addWidget(name)
            row.addStretch()
            row.addWidget(value)

            yolo_layout.addLayout(row)
            self.yolo_details[vehicle_type] = value

        self.yolo_road = QLabel("Selected road: --")
        self.yolo_road.setObjectName("SmallText")

        self.yolo_timestamp = QLabel("Last update: --")
        self.yolo_timestamp.setObjectName("SmallText")

        yolo_layout.addWidget(yolo_caption)
        yolo_layout.addWidget(self.yolo_total)
        yolo_layout.addSpacing(8)
        yolo_layout.addLayout(self.create_divider_layout())
        yolo_layout.addWidget(self.yolo_road)
        yolo_layout.addWidget(self.yolo_timestamp)

        yolo_panel.layout().addLayout(yolo_layout)
        content_layout.addWidget(yolo_panel, 0, 1)

        roads_panel = self.create_panel("LIVE ROAD INTELLIGENCE")

        roads_layout = QVBoxLayout()
        roads_layout.setContentsMargins(12, 10, 12, 12)

        self.roads_table = QTableWidget(0, 5)
        self.roads_table.setHorizontalHeaderLabels([
            "ROAD",
            "AI RISK",
            "TRAFFIC SPEED",
            "TRAFFIC SOURCE",
            "RISK STATUS"
        ])

        self.prepare_table(self.roads_table)

        roads_layout.addWidget(self.roads_table)
        roads_panel.layout().addLayout(roads_layout)

        content_layout.addWidget(roads_panel, 1, 0, 1, 2)

        route_panel = self.create_panel("ROUTE PERFORMANCE HISTORY")

        route_layout = QVBoxLayout()
        route_layout.setContentsMargins(12, 10, 12, 12)

        self.route_summary = QLabel("Waiting for route history...")
        self.route_summary.setObjectName("SmallText")

        self.route_table = QTableWidget(0, 5)
        self.route_table.setHorizontalHeaderLabels([
            "DATE",
            "ROUTE",
            "SCENARIO",
            "TOTAL COST",
            "STATUS"
        ])

        self.prepare_table(self.route_table)

        route_layout.addWidget(self.route_summary)
        route_layout.addWidget(self.route_table)

        route_panel.layout().addLayout(route_layout)
        content_layout.addWidget(route_panel, 2, 0, 1, 2)

        main_layout.addLayout(content_layout)

        self.status_label = QLabel(
            "SYSTEM READY  |  Waiting for data..."
        )
        self.status_label.setObjectName("Subtitle")

        main_layout.addWidget(self.status_label)

    # -------------------------------------------------
    # UI HELPERS
    # -------------------------------------------------

    def create_panel(self, title):

        panel = QFrame()
        panel.setObjectName("Panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        heading = QLabel(title)
        heading.setObjectName("SectionTitle")

        layout.addWidget(heading)

        return panel

    def create_metric_card(self, name, value, color):

        card = QFrame()
        card.setObjectName("Panel")
        card.setMinimumHeight(105)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(15, 12, 15, 12)

        name_label = QLabel(name)
        name_label.setObjectName("MetricName")

        value_label = QLabel(value)
        value_label.setObjectName("MetricValue")
        value_label.setStyleSheet(
            f"color: {color}; font-size: 27px; font-weight: bold;"
        )

        layout.addWidget(name_label)
        layout.addWidget(value_label)
        layout.addStretch()

        return card

    def create_divider_layout(self):

        layout = QVBoxLayout()

        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(
            "background-color: #1b344d; max-height: 1px;"
        )

        layout.addWidget(line)

        return layout

    def prepare_table(self, table):

        table.setAlternatingRowColors(True)

        table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        table.verticalHeader().setVisible(False)

        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        table.setMinimumHeight(150)

    # -------------------------------------------------
    # DATA READERS
    # -------------------------------------------------

    def read_json(self, path):

        try:
            if not os.path.exists(path):
                return None

            with open(path, "r", encoding="utf-8") as file:
                return json.load(file)

        except (OSError, json.JSONDecodeError):
            return None

    def read_predictions(self):

        predictions = {}

        try:
            if not os.path.exists(PREDICTION_PATH):
                return predictions

            with open(
                PREDICTION_PATH, "r", encoding="utf-8"
            ) as file:

                for line in file:
                    parts = line.strip().split(";")

                    if len(parts) < 2:
                        continue

                    try:
                        road = parts[0].strip()
                        risk = float(parts[1].strip())

                        if road:
                            predictions[road] = max(
                                0, min(100, risk)
                            )

                    except (ValueError, TypeError):
                        continue

        except OSError:
            pass

        return predictions

    def read_live_traffic(self):

        data = self.read_json(LIVE_PATH)

        if isinstance(data, list):
            return data

        return []

    def read_yolo_data(self):

        data = self.read_json(YOLO_PATH)

        if not isinstance(data, dict):
            return None

        timestamp = data.get("timestamp")

        if not timestamp:
            return None

        try:
            recorded_at = datetime.fromisoformat(timestamp)

            if recorded_at.tzinfo is not None:
                recorded_at = recorded_at.replace(tzinfo=None)

            age = (datetime.now() - recorded_at).total_seconds()

            if age < -60 or age > 180:
                return None

        except (ValueError, TypeError):
            return None

        counts = data.get("vehicle_counts", {})

        if not isinstance(counts, dict):
            counts = {}

        clean_counts = {}

        for vehicle in VEHICLE_TYPES:
            try:
                clean_counts[vehicle] = max(
                    0, int(counts.get(vehicle, 0))
                )
            except (ValueError, TypeError):
                clean_counts[vehicle] = 0

        return {
            "road": str(data.get("road", "--")),
            "timestamp": timestamp,
            "total": sum(clean_counts.values()),
            "counts": clean_counts
        }

    def read_route_history(self):

        if not os.path.exists(ROUTE_HISTORY_PATH):
            return []

        try:
            with open(
                ROUTE_HISTORY_PATH,
                "r",
                encoding="utf-8-sig",
                newline=""
            ) as file:
                reader = csv.DictReader(file)
                return list(reader)

        except (OSError, csv.Error):
            return []

    # -------------------------------------------------
    # ANALYTICS
    # -------------------------------------------------

    def risk_category(self, risk):

        if risk >= 80:
            return "CRITICAL"

        if risk >= 60:
            return "HIGH"

        if risk >= 30:
            return "MEDIUM"

        return "LOW"

    def refresh_data(self):

        predictions = self.read_predictions()
        live_data = self.read_live_traffic()
        yolo_data = self.read_yolo_data()
        route_history = self.read_route_history()

        self.update_metrics(predictions, yolo_data)
        self.update_risk_distribution(predictions)
        self.update_roads_table(predictions, live_data)
        self.update_yolo_panel(yolo_data)
        self.update_route_history(route_history)

        tomtom_count, simulated_count = self.count_live_sources(live_data)
        source_status = self.get_source_status(
            tomtom_count, simulated_count, live_data
        )

        self.status_label.setText(
            f"SYSTEM ONLINE  |  "
            f"AI records: {len(predictions)}  |  "
            f"Live roads: {len(live_data)}  |  "
            f"TomTom: {tomtom_count}  |  "
            f"Simulated: {simulated_count}  |  "
            f"Source: {source_status}  |  "
            f"Auto refresh: 5 seconds"
        )

    def count_live_sources(self, live_data):

        tomtom_count = sum(
            1 for item in live_data
            if isinstance(item, dict)
            and item.get("source") == "TOMTOM_REAL"
        )

        simulated_count = sum(
            1 for item in live_data
            if isinstance(item, dict)
            and item.get("source") == "SIMULATED"
        )

        return tomtom_count, simulated_count

    @staticmethod
    def get_source_status(tomtom_count, simulated_count, live_data):

        if tomtom_count == len(live_data) and live_data:
            return "ALL TOMTOM"

        if tomtom_count > 0:
            return "MIXED DATA"

        if simulated_count > 0:
            return "SIMULATION"

        return "NO LIVE SOURCE"

    def update_metrics(self, predictions, yolo_data):

        road_count = len(predictions)

        average_risk = (
            sum(predictions.values()) / road_count
            if road_count else 0
        )

        critical = sum(
            1 for risk in predictions.values()
            if risk >= 80
        )

        vehicle_total = (
            yolo_data["total"] if yolo_data else 0
        )

        self.metric_values["roads"].setText(str(road_count))

        self.metric_values["average_risk"].setText(
            f"%{average_risk:.1f}"
        )

        self.metric_values["critical"].setText(str(critical))
        self.metric_values["vehicles"].setText(str(vehicle_total))

    def update_risk_distribution(self, predictions):

        categories = {
            "low": 0,
            "medium": 0,
            "high": 0,
            "critical": 0
        }

        for risk in predictions.values():

            if risk >= 80:
                categories["critical"] += 1
            elif risk >= 60:
                categories["high"] += 1
            elif risk >= 30:
                categories["medium"] += 1
            else:
                categories["low"] += 1

        total = len(predictions)

        for key, count in categories.items():

            self.risk_rows[key]["count"].setText(
                f"{count} roads"
            )

            percentage = (
                int(count / total * 100)
                if total else 0
            )

            self.risk_rows[key]["progress"].setValue(percentage)

    # -------------------------------------------------
    # ROAD TABLE HELPERS
    # -------------------------------------------------

    @staticmethod
    def build_live_road_lookup(live_data):

        live_by_road = {}

        for item in live_data:
            if not isinstance(item, dict):
                continue

            road = item.get("road")

            if road:
                live_by_road[str(road)] = item

        return live_by_road

    @staticmethod
    def format_traffic_speed(speed):

        try:
            return f"{float(speed):.1f} km/h"
        except (ValueError, TypeError):
            return "--"

    @staticmethod
    def get_risk_color(risk):

        if risk >= 80:
            return "#ff5d70"

        if risk >= 60:
            return "#f6ad45"

        if risk >= 30:
            return "#f6d365"

        return "#25d69a"

    @staticmethod
    def get_source_color(source):

        if source == "TOMTOM_REAL":
            return "#25d69a"

        if source == "SIMULATED":
            return "#f6ad45"

        return "#829bb5"

    def set_road_table_item(self, row_index, column, value, color=None):

        item = QTableWidgetItem(str(value))

        item.setTextAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        if color:
            item.setForeground(QColor(color))

        self.roads_table.setItem(row_index, column, item)

    def update_single_road_row(self, row_index, road, risk, live):

        speed = live.get("average_speed", "--")
        source = live.get("source", "NO DATA")
        status = self.risk_category(risk)

        values = [
            road,
            f"{risk:.1f}%",
            self.format_traffic_speed(speed),
            str(source),
            status
        ]

        colors = {
            1: self.get_risk_color(risk),
            3: self.get_source_color(source),
            4: RISK_COLORS[status]
        }

        for column, value in enumerate(values):
            self.set_road_table_item(
                row_index,
                column,
                value,
                colors.get(column)
            )

    def update_roads_table(self, predictions, live_data):

        live_by_road = self.build_live_road_lookup(live_data)

        roads = sorted(
            predictions.items(),
            key=lambda item: item[1],
            reverse=True
        )

        self.roads_table.setRowCount(len(roads))

        for row_index, (road, risk) in enumerate(roads):
            live = live_by_road.get(road, {})
            self.update_single_road_row(
                row_index, road, risk, live
            )

    # -------------------------------------------------
    # YOLO PANEL
    # -------------------------------------------------

    def update_yolo_panel(self, yolo_data):

        if not yolo_data:

            self.yolo_total.setText("NO DATA")

            for label in self.yolo_details.values():
                label.setText("0")

            self.yolo_road.setText(
                "Selected road: No recent YOLO data"
            )

            self.yolo_timestamp.setText(
                "Camera data is unavailable or older than 3 minutes"
            )

            return

        self.yolo_total.setText(str(yolo_data["total"]))

        for vehicle, label in self.yolo_details.items():
            label.setText(
                str(yolo_data["counts"].get(vehicle, 0))
            )

        self.yolo_road.setText(
            f"Selected road: {yolo_data['road']}"
        )

        self.yolo_timestamp.setText(
            f"Last update: {yolo_data['timestamp']}"
        )

    # -------------------------------------------------
    # ROUTE HISTORY HELPERS
    # -------------------------------------------------

    @staticmethod
    def calculate_valid_route_costs(records):

        valid_costs = []

        for record in records:
            try:
                cost = float(record.get("Toplam_Maliyet", ""))
                valid_costs.append(cost)
            except (ValueError, TypeError):
                continue

        return valid_costs

    @staticmethod
    def get_route_display_name(record):

        start = record.get("Baslangic", "?")
        target = record.get("Hedef", "?")
        route = record.get("Bulunan_Rota", "--")

        if not route or route == "--":
            return f"{start} → {target}"

        return route

    @staticmethod
    def get_route_row_values(record):

        return [
            record.get("Tarih", "--"),
            AnalyticsPanel.get_route_display_name(record),
            record.get("Senaryo", "--"),
            record.get("Toplam_Maliyet", "--"),
            record.get("Durum", "--")
        ]

    @staticmethod
    def get_route_status_color(status):

        status_text = str(status).upper()

        if (
            "SUCCESS" in status_text
            or "BAŞAR" in status_text
            or "BASAR" in status_text
        ):
            return "#25d69a"

        if "FAIL" in status_text or "HATA" in status_text:
            return "#ff5d70"

        return None

    def update_route_table_row(self, row_index, record):

        values = self.get_route_row_values(record)

        for column, value in enumerate(values):
            color = None

            if column == 4:
                color = self.get_route_status_color(value)

            item = QTableWidgetItem(str(value))

            item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            if color:
                item.setForeground(QColor(color))

            self.route_table.setItem(
                row_index, column, item
            )

    def update_route_history(self, records):

        records = records[-100:]

        total = len(records)
        valid_costs = self.calculate_valid_route_costs(records)

        average_cost = (
            sum(valid_costs) / len(valid_costs)
            if valid_costs else 0
        )

        self.route_summary.setText(
            f"Recorded calculations: {total}   |   "
            f"Average route cost: {average_cost:.2f}   |   "
            f"Valid cost records: {len(valid_costs)}"
        )

        displayed = records[-10:][::-1]

        self.route_table.setRowCount(len(displayed))

        for row_index, record in enumerate(displayed):
            self.update_route_table_row(row_index, record)
