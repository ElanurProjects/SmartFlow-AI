
import os
import sys
import math
import json
from datetime import datetime

from PySide6.QtWidgets import QWidget
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont,
    QLinearGradient, QRadialGradient
)
from PySide6.QtCore import (
    Qt, QPointF, QTimer, QRectF
)


# --------------------------------------------------
# PROJECT PATH AND SHARED DATA MANAGER
# --------------------------------------------------

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from ai_engine.traffic_data_manager import (
    TrafficDataManager,
    TrafficDataError
)


class TrafficMapWidget(QWidget):

    BG = "#07111f"
    PANEL = "#0b1a2b"
    PANEL_ALT = "#10243a"
    BORDER = "#1b3852"
    CYAN = "#38d5ff"
    BLUE = "#168bd0"
    TEXT = "#e8f3fc"
    MUTED = "#7891aa"
    GREEN = "#25d69a"
    YELLOW = "#f6c453"
    ORANGE = "#f6a545"
    RED = "#ff5d70"

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumSize(650, 420)

        self.predictions = {}
        self.live_data = {}
        self.live_timestamp = "--"
        self.live_connected = False
        self.selected_route = []
        self.animation_phase = 0

        self.prediction_path = os.path.join(
            BASE_DIR, "data", "ai_prediction.txt"
        )

        self.load_predictions()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(
            self.refresh_predictions
        )
        self.refresh_timer.start(2000)

        self.animation_timer = QTimer(self)
        self.animation_timer.timeout.connect(
            self.animate_map
        )
        self.animation_timer.start(70)

    # --------------------------------------------------
    # DATA
    # --------------------------------------------------

    # LIVE TRAFFIC DATA CONNECTION

    def load_predictions(self):

        try:
            new_predictions = (
                TrafficDataManager.load_predictions(
                    self.prediction_path,
                    require_all=True
                )
            )

            self.predictions = new_predictions

        except (TrafficDataError, OSError, ValueError):
            self.predictions = {}

        live_path = os.path.join(
            BASE_DIR, "data", "live_traffic.json"
        )

        try:
            with open(
                live_path, "r", encoding="utf-8"
            ) as file:

                live_records = json.load(file)

            if not isinstance(live_records, list):
                raise ValueError("Invalid live data format")

            updated_predictions = self.predictions.copy()

            for record in live_records:

                road = record.get("road")

                if road not in (
                    "R1", "R2", "R3", "R4",
                    "R5", "R6", "R7"
                ):
                    continue

                vehicles = max(
                    0, int(record["vehicle_count"])
                )

                speed = max(
                    0, float(record["average_speed"])
                )

                # Simulation-based traffic risk index.
                # This is not a trained AI prediction.
                vehicle_factor = min(
                    vehicles / 600.0, 1.0
                )

                speed_factor = (
                    1.0 - min(speed, 120.0) / 120.0
                )

                risk = min(
                    100.0,
                    max(
                        0.0,
                        (
                            vehicle_factor * 65
                            + speed_factor * 35
                        )
                    )
                )

                updated_predictions[road] = risk

            self.predictions = updated_predictions
            self.live_data = {
                record.get("road"): record
                for record in live_records
                if record.get("road")
            }

            self.live_connected = True
            self.live_timestamp = datetime.now().strftime(
                "%H:%M:%S"
            )

        except (OSError, ValueError, TypeError, KeyError):

            self.live_connected = False
            self.live_data = {}

    def refresh_predictions(self):

        old_predictions = self.predictions.copy()

        self.load_predictions()

        if old_predictions != self.predictions:
            self.update()

    def set_route(self, route):

        self.selected_route = route or []
        self.update()

    def animate_map(self):

        self.animation_phase = (
            self.animation_phase + 3
        ) % 360

        self.update()

    # --------------------------------------------------
    # DATA HELPERS
    # --------------------------------------------------

    def risk_color(self, road):

        risk = self.predictions.get(road)

        if risk is None:
            return QColor(self.MUTED)

        category = TrafficDataManager.classify_risk(risk)

        colors = {
            "DUSUK": self.GREEN,
            "ORTA": self.YELLOW,
            "YUKSEK": self.ORANGE,
            "KRITIK": self.RED
        }

        return QColor(colors[category])

    def risk_label(self, value):

        category = TrafficDataManager.classify_risk(value)

        labels = {
            "DUSUK": "LOW",
            "ORTA": "MEDIUM",
            "YUKSEK": "HIGH",
            "KRITIK": "CRITICAL"
        }

        return labels[category]

    def format_risk(self, value):

        if value is None:
            return "--"

        return f"{value:.2f}%"

    def draw_text(
        self, painter, x, y, text,
        size=10, color=None, bold=False
    ):

        painter.setPen(
            QColor(color or self.TEXT)
        )

        painter.setFont(
            QFont(
                "Segoe UI",
                size,
                QFont.Weight.Bold if bold
                else QFont.Weight.Normal
            )
        )

        painter.drawText(
            int(x), int(y), str(text)
        )

    def draw_panel(
        self, painter, x, y, width, height,
        fill=None, border=None, radius=12
    ):

        painter.setBrush(
            QColor(fill or self.PANEL)
        )

        painter.setPen(
            QPen(
                QColor(border or self.BORDER),
                1
            )
        )

        painter.drawRoundedRect(
            QRectF(x, y, width, height),
            radius, radius
        )

    def draw_grid(self, painter, rect):

        painter.save()
        painter.setClipRect(rect)

        painter.setPen(
            QPen(QColor("#12263a"), 1)
        )

        x = int(rect.left())

        while x <= rect.right():

            painter.drawLine(
                x, int(rect.top()),
                x, int(rect.bottom())
            )

            x += 25

        y = int(rect.top())

        while y <= rect.bottom():

            painter.drawLine(
                int(rect.left()), y,
                int(rect.right()), y
            )

            y += 25

        painter.setPen(
            QPen(QColor("#1b344c"), 1)
        )

        x = int(rect.left())

        while x <= rect.right():

            painter.drawLine(
                x, int(rect.top()),
                x, int(rect.bottom())
            )

            x += 100

        y = int(rect.top())

        while y <= rect.bottom():

            painter.drawLine(
                int(rect.left()), y,
                int(rect.right()), y
            )

            y += 100

        painter.restore()

    # --------------------------------------------------
    # HEADER
    # --------------------------------------------------

    def draw_header(self, painter):

        self.draw_text(
            painter, 35, 43,
            "SMARTFLOW",
            10, self.CYAN, True
        )

        self.draw_text(
            painter, 35, 76,
            "Traffic Network Intelligence",
            22, self.TEXT, True
        )

        self.draw_text(
            painter, 36, 99,
            "AI-POWERED ROAD MONITORING  /  NETWORK OVERVIEW",
            8, self.MUTED, True
        )

        self.draw_panel(
            painter, 925, 32, 235, 45,
            "#0c2030", "#1b4056", 9
        )

        pulse = 0.5 + (
            math.sin(
                math.radians(self.animation_phase * 2)
            ) + 1
        ) * 0.25

        glow = QColor(self.GREEN)
        glow.setAlpha(int(45 + pulse * 100))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)

        painter.drawEllipse(
            QRectF(944, 49, 12, 12)
        )

        painter.setBrush(QColor(self.GREEN))

        painter.drawEllipse(
            QRectF(947, 52, 6, 6)
        )

        self.draw_text(
            painter, 966, 59,
            "SIMULATED LIVE FEED",
            9, self.GREEN, True
        )

        self.draw_text(
            painter, 1115, 59,
            self.live_timestamp if self.live_connected else "OFFLINE",
            8, self.GREEN if self.live_connected else self.RED, True
        )

        painter.setPen(
            QPen(QColor(self.BORDER), 1)
        )

        painter.drawLine(
            35, 116, 1160, 116
        )

    # --------------------------------------------------
    # NETWORK MAP
    # --------------------------------------------------

    def draw_map_background(self, painter):

        self.draw_panel(
            painter, 30, 135, 830, 500,
            "#091827", "#1b3852", 14
        )

        map_rect = QRectF(
            31, 136, 828, 498
        )

        self.draw_grid(painter, map_rect)

        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(QColor(22, 139, 208, 13))

        painter.drawEllipse(
            QRectF(90, 190, 290, 250)
        )

        painter.setBrush(QColor(56, 213, 255, 10))

        painter.drawEllipse(
            QRectF(440, 300, 330, 260)
        )

        self.draw_text(
            painter, 52, 164,
            "REGIONAL ROAD NETWORK",
            9, self.TEXT, True
        )

        self.draw_text(
            painter, 52, 182,
            "INTERSECTION TOPOLOGY  /  RISK OVERLAY",
            7, self.MUTED
        )

        self.draw_text(
            painter, 770, 164,
            "MAP 01",
            8, self.CYAN, True
        )

        painter.setPen(
            QPen(QColor("#29435a"), 1)
        )

        for x in range(100, 850, 100):

            painter.drawLine(
                x, 200, x, 610
            )

        for y in range(250, 630, 100):

            painter.drawLine(
                50, y, 840, y
            )

    def draw_road(
        self, painter, road, start_point,
        end_point, selected
    ):

        color = (
            QColor(self.CYAN)
            if selected
            else self.risk_color(road)
        )

        if selected:

            glow_alpha = int(
                35 + (
                    math.sin(
                        math.radians(
                            self.animation_phase * 2
                        )
                    ) + 1
                ) * 25
            )

            glow = QColor(self.CYAN)
            glow.setAlpha(glow_alpha)

            painter.setPen(
                QPen(
                    glow, 30,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap
                )
            )

            painter.drawLine(
                start_point, end_point
            )

            painter.setPen(
                QPen(
                    QColor(56, 213, 255, 100),
                    15,
                    Qt.PenStyle.SolidLine,
                    Qt.PenCapStyle.RoundCap
                )
            )

            painter.drawLine(
                start_point, end_point
            )

        painter.setPen(
            QPen(
                QColor("#1b3045"), 13,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap
            )
        )

        painter.drawLine(
            start_point, end_point
        )

        painter.setPen(
            QPen(
                QColor("#38536d"), 1,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap
            )
        )

        painter.drawLine(
            start_point, end_point
        )

        painter.setPen(
            QPen(
                color, 5 if not selected else 6,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap
            )
        )

        painter.drawLine(
            start_point, end_point
        )

        painter.setPen(
            QPen(
                QColor("#d4e7f4"),
                1,
                Qt.PenStyle.DotLine
            )
        )

        painter.drawLine(
            start_point, end_point
        )

        if selected:

            phase = (
                self.animation_phase / 360.0
            )

            particle_x = (
                start_point.x()
                + (end_point.x() - start_point.x())
                * phase
            )

            particle_y = (
                start_point.y()
                + (end_point.y() - start_point.y())
                * phase
            )

            painter.setPen(Qt.PenStyle.NoPen)

            painter.setBrush(
                QColor(56, 213, 255, 45)
            )

            painter.drawEllipse(
                QPointF(particle_x, particle_y),
                12, 12
            )

            painter.setBrush(
                QColor("#ffffff")
            )

            painter.drawEllipse(
                QPointF(particle_x, particle_y),
                3, 3
            )

        middle_x = (
            start_point.x() + end_point.x()
        ) / 2

        middle_y = (
            start_point.y() + end_point.y()
        ) / 2

        risk = self.predictions.get(road)

        self.draw_panel(
            painter,
            middle_x - 36,
            middle_y - 23,
            72, 42,
            "#0b1a2b",
            "#29445d",
            7
        )

        self.draw_text(
            painter,
            middle_x - 26,
            middle_y - 5,
            road,
            9, self.TEXT, True
        )

        risk_text = self.format_risk(risk)

        self.draw_text(
            painter,
            middle_x - 26,
            middle_y + 11,
            risk_text,
            9, color.name(), True
        )

    def draw_intersection(
        self, painter, name, point, selected
    ):

        glow = QColor(self.CYAN)
        glow.setAlpha(35 if selected else 15)

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)

        painter.drawEllipse(
            point, 34, 34
        )

        painter.setBrush(
            QColor("#10283d")
        )

        painter.setPen(
            QPen(
                QColor(self.CYAN)
                if selected
                else QColor("#35536e"),
                2
            )
        )

        painter.drawEllipse(
            point, 23, 23
        )

        gradient = QRadialGradient(
            point.x() - 5,
            point.y() - 7,
            25
        )

        gradient.setColorAt(
            0, QColor("#24688b")
        )

        gradient.setColorAt(
            1, QColor("#0b1c2d")
        )

        painter.setBrush(gradient)

        painter.setPen(
            QPen(
                QColor("#56d4fa")
                if selected
                else QColor("#42627e"),
                1
            )
        )

        painter.drawEllipse(
            point, 16, 16
        )

        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(
            QColor(self.CYAN)
            if selected
            else QColor("#7b9bb5")
        )

        painter.drawEllipse(
            point, 3, 3
        )

        painter.setPen(QColor("#ffffff"))

        painter.setFont(
            QFont(
                "Segoe UI", 10,
                QFont.Weight.Bold
            )
        )

        painter.drawText(
            QRectF(
                point.x() - 18,
                point.y() - 17,
                36, 34
            ),
            Qt.AlignmentFlag.AlignCenter,
            name
        )

    def draw_network(self, painter):

        nodes = {
            "A": QPointF(120, 385),
            "B": QPointF(310, 265),
            "C": QPointF(310, 525),
            "D": QPointF(575, 265),
            "E": QPointF(790, 385)
        }

        roads = [
            ("R1", "A", "B"),
            ("R2", "A", "C"),
            ("R3", "B", "D"),
            ("R4", "C", "D"),
            ("R5", "B", "C"),
            ("R6", "D", "E"),
            ("R7", "C", "E")
        ]

        route_pairs = set()

        for index in range(
            len(self.selected_route) - 1
        ):

            route_pairs.add((
                self.selected_route[index],
                self.selected_route[index + 1]
            ))

        for road, start, end in roads:

            selected = (
                (start, end) in route_pairs
                or (end, start) in route_pairs
            )

            self.draw_road(
                painter,
                road,
                nodes[start],
                nodes[end],
                selected
            )

        for name, point in nodes.items():

            self.draw_intersection(
                painter,
                name,
                point,
                name in self.selected_route
            )

        self.draw_text(
            painter, 55, 615,
            "NETWORK NODES: 05",
            7, self.MUTED, True
        )

        self.draw_text(
            painter, 235, 615,
            "CONNECTED ROADS: 07",
            7, self.MUTED, True
        )

        self.draw_text(
            painter, 445, 615,
            "GRAPH MODEL: DIJKSTRA",
            7, self.CYAN, True
        )

    # --------------------------------------------------
    # RIGHT INTELLIGENCE PANEL
    # --------------------------------------------------

    def draw_network_summary(self, painter):

        self.draw_panel(
            painter, 880, 135, 280, 145,
            "#0b1a2b", "#1b3852", 12
        )

        self.draw_text(
            painter, 902, 165,
            "NETWORK OVERVIEW",
            10, self.TEXT, True
        )

        self.draw_text(
            painter, 902, 184,
            "CURRENT PREDICTION SNAPSHOT",
            7, self.MUTED
        )

        values = list(
            self.predictions.values()
        )

        average = (
            sum(values) / len(values)
            if values else 0
        )

        critical = sum(
            1 for value in values
            if TrafficDataManager.classify_risk(value) == "KRITIK"
        )

        high = sum(
            1 for value in values
            if TrafficDataManager.classify_risk(value) == "YUKSEK"
        )

        self.draw_text(
            painter, 902, 226,
            f"{len(values):02d}",
            23, self.CYAN, True
        )

        self.draw_text(
            painter, 902, 246,
            "ROAD RECORDS",
            7, self.MUTED, True
        )

        self.draw_text(
            painter, 990, 226,
            f"{average:.2f}%",
            20, self.YELLOW, True
        )

        self.draw_text(
            painter, 990, 246,
            "AVERAGE RISK",
            7, self.MUTED, True
        )

        self.draw_text(
            painter, 1080, 226,
            f"{critical:02d}",
            23, self.RED, True
        )

        self.draw_text(
            painter, 1080, 246,
            "CRITICAL",
            7, self.MUTED, True
        )

        # Risk distribution

        self.draw_panel(
            painter, 880, 295, 280, 125,
            "#0b1a2b", "#1b3852", 12
        )

        self.draw_text(
            painter, 902, 325,
            "RISK DISTRIBUTION",
            10, self.TEXT, True
        )

        self.draw_text(
            painter, 902, 345,
            "PREDICTED ROAD CONDITIONS",
            7, self.MUTED
        )

        total = max(len(values), 1)

        categories = [
            (
                "LOW",
                sum(
                    1 for v in values
                    if TrafficDataManager.classify_risk(v) == "DUSUK"
                ),
                self.GREEN
            ),
            (
                "MED",
                sum(
                    1 for v in values
                    if TrafficDataManager.classify_risk(v) == "ORTA"
                ),
                self.YELLOW
            ),
            ("HIGH", high, self.ORANGE),
            ("CRIT", critical, self.RED)
        ]

        bar_x = 902
        bar_y = 362
        bar_width = 235
        bar_height = 9

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#172b3e"))

        painter.drawRoundedRect(
            QRectF(
                bar_x, bar_y,
                bar_width, bar_height
            ),
            4, 4
        )

        current_x = bar_x

        for label, count, color in categories:

            segment_width = (
                bar_width * count / total
            )

            if segment_width > 0:

                painter.setBrush(color)

                painter.drawRoundedRect(
                    QRectF(
                        current_x, bar_y,
                        segment_width, bar_height
                    ),
                    3, 3
                )

            current_x += segment_width

        legend_x = [902, 963, 1020, 1080]

        for index, (label, count, color) in enumerate(categories):

            x = legend_x[index]

            painter.setBrush(color)

            painter.drawEllipse(
                QRectF(x, 390, 7, 7)
            )

            self.draw_text(
                painter, x + 12, 398,
                f"{label} {count}",
                7, self.MUTED, True
            )

        # Road intelligence

        self.draw_panel(
            painter, 880, 435, 280, 200,
            "#0b1a2b", "#1b3852", 12
        )

        self.draw_text(
            painter, 902, 465,
            "ROAD INTELLIGENCE",
            10, self.TEXT, True
        )

        self.draw_text(
            painter, 902, 484,
            "HIGHEST PREDICTED RISK",
            7, self.MUTED
        )

        sorted_roads = sorted(
            self.predictions.items(),
            key=lambda item: item[1],
            reverse=True
        )

        if not sorted_roads:

            self.draw_text(
                painter, 902, 530,
                "Waiting for prediction data...",
                9, self.MUTED
            )

            return

        for index, (road, value) in enumerate(
            sorted_roads[:4]
        ):

            y = 512 + index * 29

            color = self.risk_color(road)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)

            painter.drawRoundedRect(
                QRectF(902, y - 9, 3, 17),
                2, 2
            )

            self.draw_text(
                painter, 916, y + 3,
                road,
                9, self.TEXT, True
            )

            painter.setBrush(
                QColor("#172b3e")
            )

            painter.drawRoundedRect(
                QRectF(960, y - 5, 105, 6),
                3, 3
            )

            painter.setBrush(color)

            painter.drawRoundedRect(
                QRectF(
                    960, y - 5,
                    105 * value / 100, 6
                ),
                3, 3
            )

            self.draw_text(
                painter, 1070, y + 3,
                f"{value:.2f}%",
                9, color.name(), True
            )

    # --------------------------------------------------
    # ROUTE + FOOTER
    # --------------------------------------------------

    def draw_route_bar(self, painter):

        self.draw_panel(
            painter, 30, 650, 1130, 66,
            "#0c2031", "#1c4059", 11
        )

        self.draw_text(
            painter, 52, 677,
            "ROUTE OPTIMIZATION",
            8, self.CYAN, True
        )

        self.draw_text(
            painter, 52, 696,
            "DIJKSTRA ENGINE",
            7, self.MUTED
        )

        if self.selected_route:

            route_text = "  >  ".join(
                self.selected_route
            )

            self.draw_text(
                painter, 255, 688,
                route_text,
                15, self.TEXT, True
            )

            self.draw_text(
                painter, 820, 678,
                "OPTIMIZED PATH",
                8, self.GREEN, True
            )

            self.draw_text(
                painter, 820, 696,
                f"{len(self.selected_route)} NODES CONNECTED",
                7, self.MUTED
            )

        else:

            self.draw_text(
                painter, 255, 688,
                "No route calculated yet",
                11, self.MUTED
            )

            self.draw_text(
                painter, 820, 688,
                "AWAITING ROUTE ENGINE",
                8, self.MUTED, True
            )

    def draw_legend(self, painter):

        items = [
            ("LOW", self.GREEN),
            ("MEDIUM", self.YELLOW),
            ("HIGH", self.ORANGE),
            ("CRITICAL", self.RED),
            ("SELECTED ROUTE", self.CYAN)
        ]

        x = 40

        for label, color in items:

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))

            painter.drawEllipse(
                QRectF(x, 738, 8, 8)
            )

            self.draw_text(
                painter, x + 14, 746,
                label,
                7, self.MUTED, True
            )

            x += (
                125 if label != "SELECTED ROUTE"
                else 170
            )

        self.draw_text(
            painter, 1000, 746,
            "SMARTFLOW AI  /  NETWORK VIEW",
            7, "#526b83", True
        )

    # --------------------------------------------------
    # MAIN RENDER
    # --------------------------------------------------

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        width = self.width()
        height = self.height()

        painter.fillRect(
            self.rect(),
            QColor(self.BG)
        )

        canvas_width = 1200
        canvas_height = 760

        scale_x = width / canvas_width
        scale_y = height / canvas_height

        scale = min(scale_x, scale_y)

        offset_x = (
            width - canvas_width * scale
        ) / 2

        offset_y = (
            height - canvas_height * scale
        ) / 2

        painter.translate(offset_x, offset_y)
        painter.scale(scale, scale)

        self.draw_header(painter)

        self.draw_map_background(painter)
        self.draw_network(painter)

        self.draw_network_summary(painter)

        self.draw_route_bar(painter)
        self.draw_legend(painter)

        painter.end()
