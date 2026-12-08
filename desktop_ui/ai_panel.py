
import os
import sys
import json
from datetime import datetime, timezone

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QScrollArea, QProgressBar,
    QGridLayout
)
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont, QLinearGradient,
    QRadialGradient
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ai_engine.traffic_data_manager import (
    TrafficDataManager,
    TrafficDataError
)

BG = "#07111f"
PANEL = "#0b1a2b"
BORDER = "#1b3852"
CYAN = "#38d5ff"
TEXT = "#e8f3fc"
MUTED = "#7891aa"
GREEN = "#25d69a"
YELLOW = "#f6c453"
ORANGE = "#f6a545"
RED = "#ff5d70"
PURPLE = "#a78bfa"

MAX_DATA_AGE_SECONDS = 180


def parse_timestamp(value):
    if not value:
        return None

    try:
        result = datetime.fromisoformat(
            str(value).replace("Z", "+00:00")
        )

        if result.tzinfo is None:
            result = result.replace(tzinfo=timezone.utc)

        return result.astimezone(timezone.utc)

    except (ValueError, TypeError):
        return None


def timestamp_age(timestamp):
    recorded = parse_timestamp(timestamp)

    if recorded is None:
        return None

    return (datetime.now(timezone.utc) - recorded).total_seconds()


def format_timestamp(timestamp):
    recorded = parse_timestamp(timestamp)

    if recorded is None:
        return "UNKNOWN TIME"

    return recorded.astimezone().strftime("%d.%m.%Y %H:%M:%S")


class NeuralNetworkVisual(QWidget):

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(190)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        width, height = self.width(), self.height()

        gradient = QLinearGradient(0, 0, width, height)
        gradient.setColorAt(0, QColor("#0b2941"))
        gradient.setColorAt(0.55, QColor("#0a1d32"))
        gradient.setColorAt(1, QColor("#101a32"))
        painter.fillRect(self.rect(), gradient)

        painter.setPen(QPen(QColor(40, 100, 140, 35), 1))

        for x in range(0, width, 25):
            painter.drawLine(x, 0, x, height)

        for y in range(0, height, 25):
            painter.drawLine(0, y, width, y)

        layers = [
            [0.08, 0.30, 0.55, 0.80],
            [0.18, 0.43, 0.68],
            [0.10, 0.34, 0.58, 0.82],
            [0.28, 0.52, 0.76]
        ]

        points = []

        for index, positions in enumerate(layers):
            x = width * (0.10 + index * 0.25)
            points.append([
                QPointF(x, height * position)
                for position in positions
            ])

        painter.setPen(QPen(QColor(56, 189, 248, 65), 1))

        for index in range(len(points) - 1):
            for point_a in points[index]:
                for point_b in points[index + 1]:
                    painter.drawLine(point_a, point_b)

        for layer_index, layer in enumerate(points):
            node_color = QColor(
                CYAN if layer_index != 3 else PURPLE
            )

            for point in layer:
                glow = QRadialGradient(point, 13)
                glow.setColorAt(0, QColor(56, 213, 255, 100))
                glow.setColorAt(1, QColor(56, 213, 255, 0))

                painter.setBrush(glow)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.drawEllipse(
                    QRectF(
                        point.x() - 13,
                        point.y() - 13,
                        26,
                        26
                    )
                )

                painter.setBrush(node_color)
                painter.drawEllipse(
                    QRectF(
                        point.x() - 4,
                        point.y() - 4,
                        8,
                        8
                    )
                )

        center = QPointF(width * 0.59, height * 0.50)

        painter.setPen(QPen(QColor(56, 213, 255, 100), 1))
        painter.setBrush(QColor(11, 40, 62, 210))
        painter.drawEllipse(center, 29, 29)

        painter.setPen(QColor(TEXT))
        painter.setFont(QFont("Segoe UI", 11, QFont.Weight.Bold))
        painter.drawText(
            QRectF(center.x() - 25, center.y() - 10, 50, 20),
            Qt.AlignmentFlag.AlignCenter,
            "AI"
        )

        painter.end()


class RiskGauge(QWidget):

    def __init__(self):
        super().__init__()
        self.value = 0.0
        self.color = CYAN
        self.setMinimumSize(165, 165)
        self.setMaximumSize(190, 190)

    def set_value(self, value, color):
        self.value = max(0.0, min(100.0, float(value)))
        self.color = color
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        side = min(self.width(), self.height()) - 24
        center = self.rect().center()

        rect = QRectF(
            center.x() - side / 2,
            center.y() - side / 2,
            side,
            side
        )

        painter.setPen(QPen(QColor("#203a53"), 11))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(rect, 0, 360 * 16)

        pen = QPen(QColor(self.color), 11)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(
            rect,
            90 * 16,
            int(-360 * self.value / 100 * 16)
        )

        painter.setPen(QColor(TEXT))
        painter.setFont(QFont("Segoe UI", 25, QFont.Weight.Bold))
        painter.drawText(
            self.rect(),
            Qt.AlignmentFlag.AlignCenter,
            f"{self.value:.2f}%"
        )

        painter.end()


class MetricTile(QFrame):

    def __init__(self, title, color, number):
        super().__init__()

        self.setObjectName("metricTile")
        self.setMinimumHeight(91)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 11, 15, 11)
        layout.setSpacing(5)

        top = QHBoxLayout()

        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"color: {MUTED}; font-size: 8px; font-weight: bold;"
        )

        number_label = QLabel(number)
        number_label.setStyleSheet(
            "color: #506d88; font-size: 8px; font-weight: bold;"
        )

        top.addWidget(title_label)
        top.addStretch()
        top.addWidget(number_label)

        self.value_label = QLabel("0")
        self.value_label.setStyleSheet(
            f"color: {color}; font-size: 25px; font-weight: bold;"
        )

        layout.addLayout(top)
        layout.addWidget(self.value_label)


class AIPredictions(QWidget):

    def __init__(self):
        super().__init__()

        self.base_dir = BASE_DIR
        self.prediction_path = os.path.join(
            self.base_dir, "data", "ai_prediction.txt"
        )
        self.live_path = os.path.join(
            self.base_dir, "data", "live_traffic.json"
        )
        self.yolo_path = os.path.join(
            self.base_dir, "data", "vehicle_count.json"
        )

        self.last_signature = None
        self.last_valid_predictions = {}

        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: Segoe UI;
            }}
            QFrame#metricTile {{
                background: #0c1c2e;
                border: 1px solid #1c3851;
                border-radius: 11px;
            }}
            QFrame#hero {{
                background: #0b2035;
                border: 1px solid #1d5272;
                border-radius: 14px;
            }}
            QFrame#panel {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 13px;
            }}
            QFrame#roadCard {{
                background: #0d1d30;
                border: 1px solid #1a354e;
                border-radius: 9px;
            }}
            QFrame#roadCard:hover {{
                background: #122a42;
                border: 1px solid #287ca3;
            }}
            QPushButton {{
                background: #103653;
                color: {CYAN};
                border: 1px solid #245477;
                border-radius: 7px;
                padding: 10px 16px;
                font-size: 9px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: #17476b;
                border: 1px solid {CYAN};
            }}
            QScrollArea {{
                border: none;
                background: transparent;
            }}
            QScrollBar:vertical {{
                background: {BG};
                width: 7px;
                margin: 0;
            }}
            QScrollBar::handle:vertical {{
                background: #294661;
                border-radius: 3px;
                min-height: 25px;
            }}
            QScrollBar::handle:vertical:hover {{
                background: {CYAN};
            }}
        """)

        self.build_interface()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.setInterval(3000)
        self.refresh_timer.timeout.connect(self.load_data)
        self.refresh_timer.start()

        self.load_data(force=True)

    # -----------------------------------------------------
    # INTERFACE
    # -----------------------------------------------------

    def build_interface(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(23, 18, 23, 15)
        root.setSpacing(11)

        self.build_header(root)
        self.build_hero(root)
        self.build_metrics(root)
        self.build_overview(root)
        self.build_road_section(root)
        self.build_explanation(root)

    def build_header(self, root):
        header = QHBoxLayout()
        title_area = QVBoxLayout()
        title_area.setSpacing(3)

        eyebrow = QLabel("SMARTFLOW AI   /   INTELLIGENCE DIVISION")
        eyebrow.setStyleSheet(
            f"color: {CYAN}; font-size: 8px; font-weight: bold;"
        )

        title = QLabel("AI Intelligence Center")
        title.setStyleSheet(
            f"font-size: 26px; font-weight: bold; color: {TEXT};"
        )

        subtitle = QLabel(
            "Predictive analytics and intelligent traffic risk assessment"
        )
        subtitle.setStyleSheet(f"font-size: 10px; color: {MUTED};")

        title_area.addWidget(eyebrow)
        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.refresh_button = QPushButton("↻   REFRESH INTELLIGENCE")
        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )
        self.refresh_button.clicked.connect(
            lambda: self.load_data(force=True)
        )

        header.addWidget(self.refresh_button)
        root.addLayout(header)

    def build_hero(self, root):
        hero = QFrame()
        hero.setObjectName("hero")

        hero_layout = QHBoxLayout(hero)
        hero_layout.setContentsMargins(18, 15, 18, 15)
        hero_layout.setSpacing(18)

        hero_text = QVBoxLayout()
        hero_text.setSpacing(8)

        hero_tag = QLabel("AI PREDICTION ENGINE")
        hero_tag.setStyleSheet(
            f"color: {CYAN}; font-size: 9px; font-weight: bold;"
        )

        hero_title = QLabel(
            "Understanding traffic.\nPredicting what comes next."
        )
        hero_title.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {TEXT};"
        )

        hero_description = QLabel(
            "Machine learning based road risk estimation "
            "and congestion intelligence."
        )
        hero_description.setWordWrap(True)
        hero_description.setStyleSheet(
            f"font-size: 9px; color: {MUTED};"
        )

        hero_text.addWidget(hero_tag)
        hero_text.addWidget(hero_title)
        hero_text.addWidget(hero_description)
        hero_text.addStretch()

        engine_status = QHBoxLayout()

        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(
            f"color: {YELLOW}; font-size: 10px;"
        )

        self.status_label = QLabel("WAITING FOR AI DATA")
        self.status_label.setStyleSheet(
            f"font-size: 8px; color: {MUTED}; font-weight: bold;"
        )

        engine_status.addWidget(self.status_dot)
        engine_status.addWidget(self.status_label)
        engine_status.addStretch()
        hero_text.addLayout(engine_status)

        hero_layout.addLayout(hero_text, 3)

        self.network_visual = NeuralNetworkVisual()
        self.network_visual.setMinimumWidth(220)
        self.network_visual.setMaximumWidth(340)
        hero_layout.addWidget(self.network_visual, 3)

        engine_info = QVBoxLayout()
        engine_info.setSpacing(8)

        engine_label = QLabel("MODEL PROFILE")
        engine_label.setStyleSheet(
            f"color: {CYAN}; font-size: 8px; font-weight: bold;"
        )

        model_name = QLabel("GRADIENT\nBOOSTING")
        model_name.setStyleSheet(
            f"font-size: 15px; font-weight: bold; color: {TEXT};"
        )

        model_type = QLabel("REGRESSION MODEL")
        model_type.setStyleSheet(
            f"font-size: 8px; color: {MUTED};"
        )

        model_line = QFrame()
        model_line.setFixedHeight(2)
        model_line.setStyleSheet(
            f"background: {CYAN}; border: none;"
        )

        engine_info.addWidget(engine_label)
        engine_info.addWidget(model_name)
        engine_info.addWidget(model_type)
        engine_info.addWidget(model_line)
        engine_info.addStretch()

        hero_layout.addLayout(engine_info, 1)
        root.addWidget(hero)

    def build_metrics(self, root):
        metrics = QGridLayout()
        metrics.setSpacing(10)

        self.total_metric = MetricTile(
            "VALID LIVE ROADS", CYAN, "01"
        )
        self.average_metric = MetricTile(
            "AVERAGE AI RISK INDEX", YELLOW, "02"
        )
        self.critical_metric = MetricTile(
            "CRITICAL SEGMENTS", RED, "03"
        )
        self.high_metric = MetricTile(
            "HIGH RISK SEGMENTS", ORANGE, "04"
        )

        for column, widget in enumerate([
            self.total_metric,
            self.average_metric,
            self.critical_metric,
            self.high_metric
        ]):
            metrics.addWidget(widget, 0, column)

        root.addLayout(metrics)

    def build_overview(self, root):
        overview = QHBoxLayout()
        overview.setSpacing(11)

        self.build_distribution_panel(overview)
        self.build_gauge_panel(overview)
        self.build_alert_panel(overview)

        root.addLayout(overview)

    def build_distribution_panel(self, overview):
        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(10)

        header = QHBoxLayout()

        title = QLabel("RISK DISTRIBUTION")
        title.setStyleSheet(
            f"font-size: 10px; font-weight: bold; color: {TEXT};"
        )

        badge = QLabel("LIVE AI PREDICTIONS")
        badge.setStyleSheet(
            f"font-size: 7px; color: {CYAN}; font-weight: bold;"
        )

        header.addWidget(title)
        header.addStretch()
        header.addWidget(badge)
        layout.addLayout(header)

        subtitle = QLabel(
            "Classification of valid live road predictions"
        )
        subtitle.setStyleSheet(
            f"font-size: 8px; color: {MUTED};"
        )
        layout.addWidget(subtitle)

        self.risk_bars = {}

        categories = [
            ("LOW", GREEN, "0–29"),
            ("MEDIUM", YELLOW, "30–59"),
            ("HIGH", ORANGE, "60–79"),
            ("CRITICAL", RED, "80–100")
        ]

        for name, color, threshold in categories:
            line = QVBoxLayout()
            line.setSpacing(4)

            top = QHBoxLayout()

            name_label = QLabel(name)
            name_label.setStyleSheet(
                f"font-size: 8px; color: {color}; font-weight: bold;"
            )

            threshold_label = QLabel(threshold)
            threshold_label.setStyleSheet(
                f"font-size: 7px; color: {MUTED};"
            )

            count_label = QLabel("0")
            count_label.setStyleSheet(
                f"font-size: 9px; color: {TEXT}; font-weight: bold;"
            )

            top.addWidget(name_label)
            top.addSpacing(5)
            top.addWidget(threshold_label)
            top.addStretch()
            top.addWidget(count_label)

            bar = QProgressBar()
            bar.setRange(0, 100)
            bar.setValue(0)
            bar.setTextVisible(False)
            bar.setFixedHeight(7)
            bar.setStyleSheet(f"""
                QProgressBar {{
                    background: #1a3047;
                    border: none;
                    border-radius: 3px;
                }}
                QProgressBar::chunk {{
                    background: {color};
                    border-radius: 3px;
                }}
            """)

            self.risk_bars[name] = (bar, count_label)

            line.addLayout(top)
            line.addWidget(bar)
            layout.addLayout(line)

        layout.addStretch()
        overview.addWidget(panel, 3)

    def build_gauge_panel(self, overview):
        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(10, 12, 10, 10)
        layout.setSpacing(3)

        title = QLabel("NETWORK RISK")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(
            f"font-size: 10px; font-weight: bold; color: {TEXT};"
        )

        subtitle = QLabel("AVERAGE PREDICTED INDEX")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(
            f"font-size: 7px; color: {MUTED};"
        )

        self.gauge = RiskGauge()

        footer = QLabel("RISK SCALE  /  0–100")
        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet(
            f"font-size: 7px; color: {MUTED};"
        )

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(
            self.gauge, 1, Qt.AlignmentFlag.AlignCenter
        )
        layout.addWidget(footer)

        overview.addWidget(panel, 2)

    def build_alert_panel(self, overview):
        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(8)

        top = QHBoxLayout()

        title = QLabel("THREAT MONITOR")
        title.setStyleSheet(
            f"font-size: 10px; font-weight: bold; color: {RED};"
        )

        self.alert_count = QLabel("0 ALERTS")
        self.alert_count.setStyleSheet(
            f"font-size: 7px; color: {MUTED}; font-weight: bold;"
        )

        top.addWidget(title)
        top.addStretch()
        top.addWidget(self.alert_count)
        layout.addLayout(top)

        line = QFrame()
        line.setFixedHeight(2)
        line.setStyleSheet(f"background: {RED}; border: none;")
        layout.addWidget(line)

        self.critical_summary = QLabel(
            "Waiting for prediction data."
        )
        self.critical_summary.setWordWrap(True)
        self.critical_summary.setStyleSheet(
            f"font-size: 9px; color: {MUTED};"
        )

        self.critical_roads_label = QLabel("—")
        self.critical_roads_label.setWordWrap(True)
        self.critical_roads_label.setStyleSheet(
            f"font-size: 11px; font-weight: bold; color: {TEXT};"
        )

        self.alert_status = QLabel("SYSTEM STANDBY")
        self.alert_status.setStyleSheet(
            f"font-size: 8px; color: {YELLOW}; font-weight: bold;"
        )

        layout.addWidget(self.critical_summary)
        layout.addWidget(self.critical_roads_label)
        layout.addStretch()
        layout.addWidget(self.alert_status)

        overview.addWidget(panel, 2)

    def build_road_section(self, root):
        header = QHBoxLayout()
        title_area = QVBoxLayout()
        title_area.setSpacing(2)

        title = QLabel("ROAD INTELLIGENCE")
        title.setStyleSheet(
            f"font-size: 12px; font-weight: bold; color: {TEXT};"
        )

        subtitle = QLabel(
            "Risk ranking, source verification and per-road update time"
        )
        subtitle.setStyleSheet(
            f"font-size: 8px; color: {MUTED};"
        )

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        self.road_count_label = QLabel("0 SEGMENTS")
        self.road_count_label.setStyleSheet(
            f"color: {CYAN}; font-size: 8px; font-weight: bold;"
        )

        header.addLayout(title_area)
        header.addStretch()
        header.addWidget(self.road_count_label)
        root.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMinimumHeight(180)

        self.road_container = QWidget()
        self.road_container.setStyleSheet(
            f"background: {BG};"
        )

        self.road_grid = QGridLayout(self.road_container)
        self.road_grid.setContentsMargins(2, 5, 2, 5)
        self.road_grid.setSpacing(10)

        self.scroll.setWidget(self.road_container)
        root.addWidget(self.scroll, 1)

    def build_explanation(self, root):
        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(7)

        title = QLabel("AI RISK INTERPRETATION")
        title.setStyleSheet(
            f"color: {CYAN}; font-size: 10px; font-weight: bold;"
        )

        self.explanation_text = QLabel(
            "Waiting for prediction data."
        )
        self.explanation_text.setWordWrap(True)
        self.explanation_text.setStyleSheet(
            f"color: {TEXT}; font-size: 9px;"
        )

        self.data_timestamp = QLabel("LAST UPDATE: WAITING")
        self.data_timestamp.setStyleSheet(
            f"color: {MUTED}; font-size: 8px;"
        )

        layout.addWidget(title)
        layout.addWidget(self.explanation_text)
        layout.addWidget(self.data_timestamp)
        root.addWidget(panel)

    # -----------------------------------------------------
    # LIVE DATA
    # -----------------------------------------------------

    def read_live_traffic(self):
        if not os.path.exists(self.live_path):
            return {}

        try:
            with open(self.live_path, "r", encoding="utf-8") as file:
                raw_data = json.load(file)

            if not isinstance(raw_data, list):
                return {}

            result = {}

            for item in raw_data:
                if not isinstance(item, dict):
                    continue

                road = str(item.get("road", "")).strip()
                timestamp = item.get("timestamp")
                source = str(
                    item.get("source", "SIMULATED")
                ).upper()

                if not road:
                    continue

                age = timestamp_age(timestamp)

                if (
                    age is None
                    or age < -30
                    or age > MAX_DATA_AGE_SECONDS
                ):
                    result[road] = {
                        "road": road,
                        "source": source,
                        "timestamp": timestamp,
                        "valid": False,
                        "reason": "STALE OR INVALID TIMESTAMP"
                    }
                    continue

                if source not in ("TOMTOM_REAL", "SIMULATED"):
                    source = "SIMULATED"

                result[road] = {
                    **item,
                    "road": road,
                    "source": source,
                    "timestamp": timestamp,
                    "age_seconds": max(0, age),
                    "valid": True
                }

            return result

        except (OSError, ValueError, TypeError):
            return {}

    def read_yolo_data(self):
        if not os.path.exists(self.yolo_path):
            return {}

        try:
            with open(self.yolo_path, "r", encoding="utf-8") as file:
                data = json.load(file)

            if not isinstance(data, dict):
                return {}

            timestamp = data.get("timestamp")
            age = timestamp_age(timestamp)

            if (
                age is None
                or age < -30
                or age > MAX_DATA_AGE_SECONDS
            ):
                return {}

            counts = data.get("vehicle_counts", {})

            if not isinstance(counts, dict):
                return {}

            road = str(data.get("road", "")).strip()

            if not road:
                return {}

            safe_counts = {}

            for name in ("Car", "Motorcycle", "Bus", "Truck"):
                try:
                    safe_counts[name] = max(
                        0, int(counts.get(name, 0))
                    )
                except (ValueError, TypeError):
                    safe_counts[name] = 0

            return {
                "road": road,
                "timestamp": timestamp,
                "total_counted": sum(safe_counts.values()),
                "vehicle_counts": safe_counts,
                "source": data.get("source", "YOLOv8")
            }

        except (OSError, ValueError, TypeError):
            return {}

    # -----------------------------------------------------
    # RISK HELPERS
    # -----------------------------------------------------

    def get_risk_color(self, risk):
        if risk >= 80:
            return RED
        if risk >= 60:
            return ORANGE
        if risk >= 30:
            return YELLOW
        return GREEN

    def get_risk_description(self, risk):
        if risk >= 80:
            return "CRITICAL"
        if risk >= 60:
            return "HIGH"
        if risk >= 30:
            return "MEDIUM"
        return "LOW"

    # -----------------------------------------------------
    # ROAD CARD
    # -----------------------------------------------------

    def create_road_card(self, road, risk, live_item):
        color = self.get_risk_color(risk)
        category = self.get_risk_description(risk)

        card = QFrame()
        card.setObjectName("roadCard")
        card.setMinimumHeight(205)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(13, 11, 13, 11)
        layout.setSpacing(7)

        header = QHBoxLayout()

        road_label = QLabel(road)
        road_label.setStyleSheet(
            f"color: {TEXT}; font-size: 16px; font-weight: bold;"
        )

        category_label = QLabel(category)
        category_label.setStyleSheet(
            f"color: {color}; font-size: 8px; font-weight: bold;"
        )

        header.addWidget(road_label)
        header.addStretch()
        header.addWidget(category_label)
        layout.addLayout(header)

        risk_label = QLabel(f"{risk:.2f}%")
        risk_label.setStyleSheet(
            f"color: {color}; font-size: 24px; font-weight: bold;"
        )
        layout.addWidget(risk_label)

        progress = QProgressBar()
        progress.setRange(0, 100)
        progress.setValue(round(risk))
        progress.setTextVisible(False)
        progress.setFixedHeight(6)
        progress.setStyleSheet(f"""
            QProgressBar {{
                background: #1a3047;
                border: none;
                border-radius: 3px;
            }}
            QProgressBar::chunk {{
                background: {color};
                border-radius: 3px;
            }}
        """)
        layout.addWidget(progress)

        details, source_label, update_label, freshness = (
            self.create_live_details(live_item)
        )

        layout.addWidget(details)
        layout.addWidget(source_label)
        layout.addWidget(update_label)
        layout.addWidget(freshness)

        yolo_label = self.create_yolo_label(road)
        layout.addWidget(yolo_label)

        return card

    def create_live_details(self, live_item):
        valid = bool(live_item.get("valid"))
        source = live_item.get("source", "NO DATA")
        timestamp = live_item.get("timestamp")

        if valid:
            vehicles = live_item.get("vehicle_count", "—")
            speed = live_item.get("average_speed", "—")

            speed_text = self.format_speed(speed)
            vehicles_text = self.format_vehicle_count(vehicles)

            details = QLabel(
                f"Traffic estimate: {vehicles_text}    |    "
                f"Average speed: {speed_text}"
            )
            details.setStyleSheet(
                f"color: {MUTED}; font-size: 8px;"
            )

            source_color = GREEN if source == "TOMTOM_REAL" else ORANGE

            source_label = QLabel(f"DATA SOURCE: {source}")
            source_label.setStyleSheet(
                f"color: {source_color}; font-size: 8px; "
                "font-weight: bold;"
            )

            update_label = QLabel(
                f"LAST ROAD UPDATE: {format_timestamp(timestamp)}"
            )
            update_label.setStyleSheet(
                f"color: {MUTED}; font-size: 8px;"
            )

            age = live_item.get("age_seconds", 0)
            freshness = QLabel(f"DATA AGE: {int(age)} seconds")
            freshness.setStyleSheet(
                f"color: {MUTED}; font-size: 8px;"
            )

            return details, source_label, update_label, freshness

        details = QLabel("Live traffic: NO VALID CURRENT DATA")
        details.setStyleSheet(f"color: {RED}; font-size: 8px;")

        source_label = QLabel(
            f"DATA SOURCE: {source} / UNVERIFIED"
        )
        source_label.setStyleSheet(
            f"color: {RED}; font-size: 8px; font-weight: bold;"
        )

        update_label = QLabel(
            f"LAST ROAD UPDATE: {format_timestamp(timestamp)}"
        )
        update_label.setStyleSheet(
            f"color: {RED}; font-size: 8px;"
        )

        freshness = QLabel("AI LIVE STATUS: BLOCKED")
        freshness.setStyleSheet(
            f"color: {RED}; font-size: 8px; font-weight: bold;"
        )

        return details, source_label, update_label, freshness

    @staticmethod
    def format_speed(speed):
        try:
            return f"{float(speed):.1f} km/h"
        except (ValueError, TypeError):
            return "—"

    @staticmethod
    def format_vehicle_count(vehicles):
        try:
            return str(int(float(vehicles)))
        except (ValueError, TypeError):
            return "—"

    def create_yolo_label(self, road):
        yolo_data = self.read_yolo_data()

        if yolo_data and yolo_data.get("road") == road:
            counts = yolo_data.get("vehicle_counts", {})
            total = yolo_data.get("total_counted", 0)

            yolo_text = (
                f"YOLO passages: {total}  |  "
                f"Cars: {counts.get('Car', 0)}  |  "
                f"Motorcycles: {counts.get('Motorcycle', 0)}  |  "
                f"Buses: {counts.get('Bus', 0)}  |  "
                f"Trucks: {counts.get('Truck', 0)}"
            )
            yolo_color = GREEN
        else:
            yolo_text = "YOLO passages: NO YOLO DATA"
            yolo_color = MUTED

        label = QLabel(yolo_text)
        label.setWordWrap(True)
        label.setStyleSheet(
            f"color: {yolo_color}; font-size: 8px; font-weight: bold;"
        )
        return label

    # -----------------------------------------------------
    # CARD HELPERS
    # -----------------------------------------------------

    def clear_road_cards(self):
        while self.road_grid.count():
            item = self.road_grid.takeAt(0)
            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def show_empty_state(self, message):
        self.clear_road_cards()

        self.total_metric.value_label.setText("0")
        self.average_metric.value_label.setText("--")
        self.critical_metric.value_label.setText("0")
        self.high_metric.value_label.setText("0")
        self.gauge.set_value(0, RED)

        for bar, count_label in self.risk_bars.values():
            bar.setValue(0)
            count_label.setText("0")

        self.status_dot.setStyleSheet(
            f"color: {RED}; font-size: 10px;"
        )
        self.status_label.setText("LIVE DATA UNAVAILABLE")

        self.alert_status.setText("DATA ERROR")
        self.alert_status.setStyleSheet(
            f"color: {RED}; font-size: 8px; font-weight: bold;"
        )

        self.critical_summary.setText(message)
        self.critical_roads_label.setText("—")
        self.alert_count.setText("0 ALERTS")
        self.road_count_label.setText("0 VALID SEGMENTS")
        self.explanation_text.setText(message)
        self.data_timestamp.setText(
            "LAST UPDATE: DATA UNAVAILABLE"
        )

    # -----------------------------------------------------
    # DATA PREPARATION
    # -----------------------------------------------------

    def get_valid_live_roads(self, live_data):
        return {
            road: item
            for road, item in live_data.items()
            if item.get("valid")
        }

    def get_clean_predictions(self, valid_live_roads):
        predictions = TrafficDataManager.load_predictions(
            self.prediction_path,
            require_all=True
        )

        if not predictions:
            return {}

        clean_predictions = {}

        for road, value in predictions.items():
            road = str(road)

            if road not in valid_live_roads:
                continue

            risk = float(value)

            if 0 <= risk <= 100:
                clean_predictions[road] = risk

        return clean_predictions

    @staticmethod
    def create_data_signature(clean_predictions, valid_live_roads):
        return tuple(sorted(
            (
                road,
                round(value, 3),
                valid_live_roads[road].get("timestamp"),
                valid_live_roads[road].get("source")
            )
            for road, value in clean_predictions.items()
        ))

    @staticmethod
    def classify_risks(roads):
        risks = [value for _, value in roads]
        total = len(roads)
        average = sum(risks) / total

        critical = sum(1 for value in risks if value >= 80)
        high = sum(1 for value in risks if 60 <= value < 80)
        medium = sum(1 for value in risks if 30 <= value < 60)
        low = sum(1 for value in risks if value < 30)

        return {
            "total": total,
            "average": average,
            "critical": critical,
            "high": high,
            "medium": medium,
            "low": low
        }

    # -----------------------------------------------------
    # METRICS AND ALERTS
    # -----------------------------------------------------

    def update_metrics(self, stats):
        total = stats["total"]
        average = stats["average"]
        critical = stats["critical"]
        high = stats["high"]

        self.total_metric.value_label.setText(str(total))
        self.average_metric.value_label.setText(f"{average:.2f}%")
        self.critical_metric.value_label.setText(str(critical))
        self.high_metric.value_label.setText(str(high))

        distribution = {
            "LOW": stats["low"],
            "MEDIUM": stats["medium"],
            "HIGH": high,
            "CRITICAL": critical
        }

        for name, count in distribution.items():
            bar, count_label = self.risk_bars[name]
            count_label.setText(str(count))
            bar.setValue(round(count / total * 100))

        self.gauge.set_value(
            average,
            self.get_risk_color(average)
        )

    def update_alerts(self, roads, stats):
        critical_roads = [
            road for road, risk in roads if risk >= 80
        ]
        high_roads = [
            road for road, risk in roads if 60 <= risk < 80
        ]

        self.alert_count.setText(
            f"{stats['critical'] + stats['high']} ALERTS"
        )

        if critical_roads:
            self.set_alert_state(
                "Critical risk detected. Monitor these road segments:",
                "  •  ".join(critical_roads),
                "CRITICAL RISK DETECTED",
                RED
            )
        elif high_roads:
            self.set_alert_state(
                "High-risk roads detected. Continue monitoring:",
                "  •  ".join(high_roads),
                "HIGH RISK",
                ORANGE
            )
        else:
            self.set_alert_state(
                "No high or critical risk segments detected.",
                "Network risk is within lower ranges.",
                "NORMAL MONITORING",
                GREEN
            )

    def set_alert_state(self, summary, roads, status, color):
        self.critical_summary.setText(summary)
        self.critical_roads_label.setText(roads)
        self.alert_status.setText(status)
        self.alert_status.setStyleSheet(
            f"color: {color}; font-size: 8px; font-weight: bold;"
        )

    # -----------------------------------------------------
    # ROAD DISPLAY
    # -----------------------------------------------------

    def render_road_cards(self, roads, valid_live_roads):
        self.clear_road_cards()

        for index, (road, risk) in enumerate(roads):
            card = self.create_road_card(
                road,
                risk,
                valid_live_roads.get(road, {})
            )

            self.road_grid.addWidget(
                card,
                index // 3,
                index % 3
            )

        self.road_count_label.setText(
            f"{len(roads)} VALID LIVE SEGMENTS"
        )

    def update_explanation(self, roads, total, valid_live_roads):
        highest_road, highest_risk = roads[0]
        lowest_road, lowest_risk = roads[-1]

        tomtom_count = sum(
            1 for item in valid_live_roads.values()
            if item.get("source") == "TOMTOM_REAL"
        )

        simulated_count = sum(
            1 for item in valid_live_roads.values()
            if item.get("source") == "SIMULATED"
        )

        self.explanation_text.setText(
            f"Highest predicted risk: {highest_road} "
            f"({highest_risk:.2f}%). "
            f"Lowest predicted risk: {lowest_road} "
            f"({lowest_risk:.2f}%). "
            f"Valid live roads: {total}. "
            f"TomTom: {tomtom_count}. Simulated: {simulated_count}. "
            "Simulated records are identified separately from TomTom data."
        )

        self.update_feed_status(simulated_count)
        self.update_latest_timestamp(valid_live_roads)

    def update_feed_status(self, simulated_count):
        if simulated_count:
            self.status_dot.setStyleSheet(
                f"color: {ORANGE}; font-size: 10px;"
            )
            self.status_label.setText(
                "LIVE DATA ACTIVE / SIMULATION FALLBACK PRESENT"
            )
        else:
            self.status_dot.setStyleSheet(
                f"color: {GREEN}; font-size: 10px;"
            )
            self.status_label.setText(
                "ALL DISPLAYED ROADS FROM TOMTOM"
            )

    def update_latest_timestamp(self, valid_live_roads):
        newest_timestamp = max(
            (
                item.get("timestamp", "")
                for item in valid_live_roads.values()
            ),
            default=""
        )

        self.data_timestamp.setText(
            "LATEST FEED UPDATE: " +
            format_timestamp(newest_timestamp)
        )

    # -----------------------------------------------------
    # MAIN DATA LOADER
    # -----------------------------------------------------

    def load_data(self, force=False):
        try:
            live_data = self.read_live_traffic()
            valid_live_roads = self.get_valid_live_roads(live_data)

            if not valid_live_roads:
                self.show_empty_state(
                    "No fresh live traffic records are available. "
                    "Start live_traffic_feed.py and wait for a new update. "
                    "Old prediction values are not displayed as current data."
                )
                return

            clean_predictions = self.get_clean_predictions(
                valid_live_roads
            )

            if not clean_predictions:
                self.show_empty_state(
                    "Fresh traffic data exists, but no matching AI prediction "
                    "is available for those roads. Run live_prediction.py again."
                    if TrafficDataManager.load_predictions(
                        self.prediction_path,
                        require_all=True
                    )
                    else "No valid AI prediction records were found."
                )
                return

            signature = self.create_data_signature(
                clean_predictions,
                valid_live_roads
            )

            if signature == self.last_signature and not force:
                self.update_live_metadata(live_data)
                return

            self.last_signature = signature
            self.last_valid_predictions = clean_predictions

            roads = sorted(
                clean_predictions.items(),
                key=lambda item: item[1],
                reverse=True
            )

            stats = self.classify_risks(roads)

            self.update_metrics(stats)
            self.update_alerts(roads, stats)
            self.render_road_cards(roads, valid_live_roads)
            self.update_explanation(
                roads,
                stats["total"],
                valid_live_roads
            )

        except (
            TrafficDataError,
            OSError,
            ValueError,
            TypeError
        ) as error:
            self.show_empty_state(
                f"AI prediction data could not be loaded: {error}"
            )

        except Exception as error:
            self.show_empty_state(
                f"Unexpected prediction error: {error}"
            )

    # -----------------------------------------------------
    # LIVE METADATA UPDATE
    # -----------------------------------------------------

    def update_live_metadata(self, live_data):
        # A changed source or timestamp changes the signature and triggers
        # a full rebuild. This method is only used when the feed is unchanged.
        return
