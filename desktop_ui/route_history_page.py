
import os
import csv
import html
import re
import statistics
from datetime import datetime, timedelta
from collections import Counter, defaultdict

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QFrame, QTableWidget,
    QTableWidgetItem, QComboBox, QMessageBox,
    QHeaderView, QFileDialog, QTextEdit, QScrollArea
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QTextDocument
from PySide6.QtPrintSupport import QPrinter


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY_FILE = os.path.join(BASE_DIR, "data", "route_history.csv")
PREDICTION_FILE = os.path.join(BASE_DIR, "data", "ai_prediction.txt")

BG = "#081321"
PANEL = "#101f33"
BORDER = "#203b56"
BLUE = "#20baff"
TEXT = "#e8f4ff"
MUTED = "#8da8c2"
GREEN = "#25d99a"
RED = "#ff647c"
YELLOW = "#ffc857"
PURPLE = "#a78bfa"

FONT_FAMILY = "Segoe UI"

SUCCESS_STATUS = "SUCCESS"
STATUS_KEY = "Durum"

SCENARIOS = ["NORMAL", "MORNING_PEAK", "RAIN_ACCIDENT"]

ROAD_MAP = {
    ("A", "B"): "R1",
    ("A", "C"): "R2",
    ("B", "D"): "R3",
    ("C", "D"): "R4",
    ("B", "C"): "R5",
    ("D", "E"): "R6",
    ("C", "E"): "R7"
}


def get_cost(record):
    try:
        value = str(record.get("Toplam_Maliyet", "")).strip()
        return float(value.replace(",", "."))
    except (ValueError, TypeError):
        return None


def get_date(record):
    value = str(record.get("Tarih", "")).strip()

    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%d.%m.%Y %H:%M:%S",
        "%d.%m.%Y %H:%M",
        "%d.%m.%Y",
        "%d/%m/%Y %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%d/%m/%Y"
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue

    return None


def normalize_route(route):
    return re.findall(r"\b[A-E]\b", str(route).upper())


def get_route_roads(route):
    nodes = normalize_route(route)
    roads = []

    for index in range(len(nodes) - 1):
        edge = tuple(sorted((nodes[index], nodes[index + 1])))
        road = ROAD_MAP.get(edge)

        if road:
            roads.append(road)

    return roads


class AnalyticsChart(QWidget):

    def __init__(self, title, chart_type="bar"):
        super().__init__()
        self.chart_title = title
        self.chart_type = chart_type
        self.data = []
        self.setMinimumHeight(220)

    def set_data(self, data):
        self.data = list(data)
        self.update()

    def draw_chart_title(self, painter):
        painter.setPen(QColor(BLUE))
        painter.setFont(QFont(FONT_FAMILY, 10, QFont.Weight.Bold))
        painter.drawText(15, 24, self.chart_title)

    def draw_empty_state(self, painter):
        painter.setPen(QColor(MUTED))
        painter.drawText(
            self.rect(),
            Qt.AlignmentFlag.AlignCenter,
            "Not enough historical data"
        )

    def get_chart_dimensions(self):
        left = 48
        right = self.width() - 18
        top = 45
        bottom = self.height() - 35

        width = max(1, right - left)
        height = max(1, bottom - top)

        maximum = max(
            max(float(item[1]) for item in self.data),
            1
        )

        return left, right, bottom, width, height, maximum

    @staticmethod
    def draw_grid(painter, left, right, bottom, height):
        painter.setPen(QPen(QColor(BORDER), 1))

        for index in range(5):
            y = bottom - height * index / 4
            painter.drawLine(left, int(y), right, int(y))

    def get_line_points(self, left, bottom, width, height, maximum):
        points = []

        for index, item in enumerate(self.data):
            x = (
                left + width / 2
                if len(self.data) == 1
                else left + index * width / (len(self.data) - 1)
            )

            y = bottom - (float(item[1]) / maximum) * height
            points.append((int(x), int(y)))

        return points

    def draw_line_labels(self, painter, points, bottom):
        painter.setPen(QColor(MUTED))
        painter.setFont(QFont(FONT_FAMILY, 7))

        step = max(1, len(self.data) // 6)

        for index, item in enumerate(self.data):
            if index % step == 0 or index == len(self.data) - 1:
                painter.drawText(
                    points[index][0] - 25,
                    bottom + 18,
                    str(item[0])[-8:]
                )

    def draw_line_chart(self, painter, dimensions):
        left, _, bottom, width, height, maximum = dimensions

        points = self.get_line_points(
            left, bottom, width, height, maximum
        )

        painter.setPen(QPen(QColor(BLUE), 3))

        for first, second in zip(points, points[1:]):
            painter.drawLine(
                first[0], first[1],
                second[0], second[1]
            )

        painter.setBrush(QColor(BLUE))
        painter.setPen(QColor(BLUE))

        for x, y in points:
            painter.drawEllipse(x - 4, y - 4, 8, 8)

        self.draw_line_labels(painter, points, bottom)

    def draw_bar_chart(self, painter, dimensions):
        left, _, bottom, width, height, maximum = dimensions

        slot = width / len(self.data)
        bar_width = max(12, min(48, slot * 0.48))

        for index, item in enumerate(self.data):
            value = float(item[1])
            bar_height = value / maximum * height

            x = left + index * slot + (slot - bar_width) / 2
            y = bottom - bar_height

            painter.setBrush(QColor(BLUE))
            painter.setPen(Qt.PenStyle.NoPen)

            painter.drawRoundedRect(
                int(x),
                int(y),
                int(bar_width),
                max(1, int(bar_height)),
                4,
                4
            )

            painter.setPen(QColor(TEXT))
            painter.setFont(QFont(FONT_FAMILY, 7))

            painter.drawText(
                int(x - 12),
                int(y - 5),
                int(bar_width + 24),
                15,
                Qt.AlignmentFlag.AlignCenter,
                f"{value:.1f}"
            )

            painter.setPen(QColor(MUTED))

            painter.drawText(
                int(x - 18),
                bottom + 18,
                int(bar_width + 36),
                15,
                Qt.AlignmentFlag.AlignCenter,
                str(item[0])[:12]
            )

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(PANEL))

        self.draw_chart_title(painter)

        if not self.data:
            self.draw_empty_state(painter)
            return

        dimensions = self.get_chart_dimensions()
        left, right, bottom, _, height, _ = dimensions

        self.draw_grid(
            painter,
            left,
            right,
            bottom,
            height
        )

        if self.chart_type == "line":
            self.draw_line_chart(painter, dimensions)
        else:
            self.draw_bar_chart(painter, dimensions)


class RouteHistoryPage(QWidget):

    def __init__(self):
        super().__init__()

        self.all_records = []
        self.period_records = []

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {BG};
                color: {TEXT};
                font-family: {FONT_FAMILY};
            }}

            QFrame#panel {{
                background-color: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}

            QLabel#title {{
                color: {TEXT};
                font-size: 24px;
                font-weight: bold;
            }}

            QLabel#subtitle {{
                color: {MUTED};
                font-size: 10px;
            }}

            QPushButton {{
                background-color: #123653;
                color: {TEXT};
                border: 1px solid #24577d;
                border-radius: 7px;
                padding: 9px 13px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: #17618f;
                border-color: {BLUE};
            }}

            QComboBox {{
                background-color: #0b192a;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 7px;
                padding: 8px;
                min-height: 18px;
            }}

            QTableWidget {{
                background-color: #0b192a;
                alternate-background-color: #10243a;
                color: {TEXT};
                border: 1px solid {BORDER};
                gridline-color: {BORDER};
                selection-background-color: #174c70;
            }}

            QHeaderView::section {{
                background-color: #142b42;
                color: {BLUE};
                padding: 9px;
                border: none;
                border-bottom: 1px solid {BORDER};
                font-weight: bold;
            }}

            QTextEdit {{
                background-color: #0b192a;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 9px;
            }}

            QScrollArea {{
                background-color: {BG};
                border: none;
            }}
        """)

        self.build_ui()
        self.load_history()

    # --------------------------------------------------
    # UI
    # --------------------------------------------------

    def build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )

        content = QWidget()
        content.setMinimumWidth(900)

        self.main_layout = QVBoxLayout(content)
        self.main_layout.setContentsMargins(22, 18, 22, 22)
        self.main_layout.setSpacing(14)

        self.build_header()
        self.build_summary()
        self.build_best_route_panel()
        self.build_charts()
        self.build_insight_panel()
        self.build_anomaly_panel()
        self.build_history_table()
        self.build_comparison_panel()
        self.build_ai_panel()

        self.scroll.setWidget(content)
        outer.addWidget(self.scroll)

    def build_header(self):
        header = QHBoxLayout()
        title_area = QVBoxLayout()

        title = QLabel("ROUTE HISTORY & PERFORMANCE CENTER")
        title.setObjectName("title")

        subtitle = QLabel(
            "SMARTFLOW AI / HISTORICAL DECISION & PERFORMANCE ANALYTICS"
        )
        subtitle.setObjectName("subtitle")

        title_area.addWidget(title)
        title_area.addWidget(subtitle)
        header.addLayout(title_area)
        header.addStretch()

        self.period_filter = QComboBox()
        self.period_filter.addItems([
            "LAST 7 DAYS",
            "LAST 30 DAYS",
            "ALL TIME"
        ])
        self.period_filter.setCurrentText("ALL TIME")
        self.period_filter.currentTextChanged.connect(self.apply_filter)

        refresh = QPushButton("⟳ REFRESH")
        refresh.clicked.connect(self.load_history)

        csv_button = QPushButton("EXPORT CSV")
        csv_button.clicked.connect(self.export_csv)

        pdf_button = QPushButton("EXPORT PDF")
        pdf_button.clicked.connect(self.export_pdf)

        header.addWidget(self.period_filter)
        header.addWidget(refresh)
        header.addWidget(csv_button)
        header.addWidget(pdf_button)

        self.main_layout.addLayout(header)

    def create_stat_card(self, layout, title, color=TEXT):
        card = QFrame()
        card.setObjectName("panel")
        card.setMinimumHeight(82)

        box = QVBoxLayout(card)
        box.setContentsMargins(12, 10, 12, 10)
        box.setSpacing(5)

        label = QLabel(title)
        label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: bold;"
        )

        value = QLabel("--")
        value.setStyleSheet(
            f"color: {color}; font-size: 17px; font-weight: bold;"
        )

        box.addWidget(label)
        box.addWidget(value)
        layout.addWidget(card)

        return value

    def build_summary(self):
        grid = QGridLayout()
        grid.setSpacing(9)

        self.total_value = self.create_stat_card(
            grid, "TOTAL CALCULATIONS"
        )
        self.success_value = self.create_stat_card(
            grid, "SUCCESS RATE", GREEN
        )
        self.average_value = self.create_stat_card(
            grid, "AVERAGE COST", BLUE
        )
        self.cost_change_value = self.create_stat_card(
            grid, "COST CHANGE", YELLOW
        )
        self.popular_route_value = self.create_stat_card(
            grid, "MOST USED ROUTE", GREEN
        )
        self.expensive_scenario_value = self.create_stat_card(
            grid, "HIGHEST COST SCENARIO", RED
        )

        self.main_layout.addLayout(grid)

    def build_best_route_panel(self):
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 12, 15, 12)

        title = QLabel("BEST HISTORICAL ROUTE")
        title.setStyleSheet(
            f"color: {GREEN}; font-size: 14px; font-weight: bold;"
        )

        self.best_route_text = QLabel(
            "Waiting for historical route records..."
        )
        self.best_route_text.setWordWrap(True)
        self.best_route_text.setStyleSheet(
            f"color: {TEXT}; font-size: 13px; padding: 8px;"
        )

        layout.addWidget(title)
        layout.addWidget(self.best_route_text)
        self.main_layout.addWidget(panel)

    def build_charts(self):
        row = QHBoxLayout()

        self.cost_chart = AnalyticsChart(
            "ROUTE COST TREND", "line"
        )
        self.scenario_chart = AnalyticsChart(
            "AVERAGE COST BY SCENARIO", "bar"
        )

        row.addWidget(self.cost_chart)
        row.addWidget(self.scenario_chart)

        self.main_layout.addLayout(row)

    def build_text_panel(self, title, color, minimum_height=100):
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 11, 14, 11)

        heading = QLabel(title)
        heading.setStyleSheet(
            f"color: {color}; font-weight: bold; font-size: 13px;"
        )

        text = QTextEdit()
        text.setReadOnly(True)
        text.setMinimumHeight(minimum_height)

        layout.addWidget(heading)
        layout.addWidget(text)

        self.main_layout.addWidget(panel)
        return text

    def build_insight_panel(self):
        self.insight_text = self.build_text_panel(
            "SYSTEM PERFORMANCE INSIGHTS", BLUE, 85
        )

    def build_anomaly_panel(self):
        self.anomaly_status = QLabel("WAITING FOR HISTORICAL DATA")
        self.anomaly_status.setStyleSheet(
            f"color: {YELLOW}; font-weight: bold;"
        )

        self.anomaly_text = self.build_text_panel(
            "ANOMALY DETECTION ENGINE", RED, 100
        )

        self.anomaly_text.parentWidget().layout().insertWidget(
            1, self.anomaly_status
        )

    def build_history_table(self):
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)

        title = QLabel("HISTORICAL ROUTE RECORDS")
        title.setStyleSheet(
            f"color: {BLUE}; font-size: 14px; font-weight: bold;"
        )

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(7)
        self.history_table.setHorizontalHeaderLabels([
            "DATE", "START", "TARGET", "SCENARIO",
            "ROUTE", "COST", "STATUS"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setMinimumHeight(220)

        layout.addWidget(title)
        layout.addWidget(self.history_table)
        self.main_layout.addWidget(panel)

    def build_comparison_panel(self):
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)

        title = QLabel("MULTI-SCENARIO ROUTE COMPARISON")
        title.setStyleSheet(
            f"color: {BLUE}; font-size: 14px; font-weight: bold;"
        )

        controls = QHBoxLayout()

        self.compare_start = QComboBox()
        self.compare_target = QComboBox()

        button = QPushButton("COMPARE SCENARIOS")
        button.clicked.connect(self.compare_scenarios)

        controls.addWidget(QLabel("START:"))
        controls.addWidget(self.compare_start)
        controls.addWidget(QLabel("TARGET:"))
        controls.addWidget(self.compare_target)
        controls.addWidget(button)

        self.comparison_table = QTableWidget()
        self.comparison_table.setColumnCount(5)
        self.comparison_table.setHorizontalHeaderLabels([
            "SCENARIO", "AVERAGE COST", "RECORD COUNT",
            "MIN COST", "MAX COST"
        ])
        self.comparison_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.comparison_table.verticalHeader().setVisible(False)
        self.comparison_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.comparison_table.setMinimumHeight(150)

        self.comparison_text = QLabel(
            "Select a start and destination to compare recorded scenarios."
        )
        self.comparison_text.setWordWrap(True)
        self.comparison_text.setStyleSheet(
            f"color: {MUTED}; padding: 5px;"
        )

        layout.addWidget(title)
        layout.addLayout(controls)
        layout.addWidget(self.comparison_table)
        layout.addWidget(self.comparison_text)

        self.main_layout.addWidget(panel)

    def build_ai_panel(self):
        self.ai_status = QLabel("GRADIENT BOOSTING DATA CHECK")
        self.ai_status.setStyleSheet(
            f"color: {YELLOW}; font-weight: bold;"
        )

        self.ai_text = self.build_text_panel(
            "AI-POWERED ROUTE INTELLIGENCE", PURPLE, 120
        )

        self.ai_text.parentWidget().layout().insertWidget(
            1, self.ai_status
        )

    # --------------------------------------------------
    # DATA
    # --------------------------------------------------

    def load_history(self):
        self.all_records = []

        if os.path.exists(HISTORY_FILE):
            try:
                with open(
                    HISTORY_FILE,
                    "r",
                    encoding="utf-8-sig",
                    newline=""
                ) as file:
                    reader = csv.DictReader(file, delimiter=";")

                    for index, row in enumerate(reader):
                        row["_source_index"] = index
                        self.all_records.append(row)

            except (OSError, csv.Error) as error:
                QMessageBox.warning(
                    self,
                    "Route History",
                    f"History file could not be read:\n{error}"
                )

        self.apply_filter()

    @staticmethod
    def get_period_limit(period):
        now = datetime.now()

        if period == "LAST 7 DAYS":
            return now - timedelta(days=7)

        if period == "LAST 30 DAYS":
            return now - timedelta(days=30)

        return None

    def apply_filter(self):
        limit = self.get_period_limit(
            self.period_filter.currentText()
        )

        self.period_records = [
            record
            for record in self.all_records
            if self.record_matches_period(record, limit)
        ]

        self.update_dashboard()

    @staticmethod
    def record_matches_period(record, limit):
        if limit is None:
            return True

        record_date = get_date(record)
        return record_date is not None and record_date >= limit

    def update_dashboard(self):
        records = self.period_records
        total = len(records)

        successful = [
            record for record in records
            if str(record.get(STATUS_KEY, "")).upper() == SUCCESS_STATUS
        ]

        known_statuses = [
            record for record in records
            if str(record.get(STATUS_KEY, "")).upper()
            in (SUCCESS_STATUS, "FAILED")
        ]

        success_rate = (
            len(successful) / len(known_statuses) * 100
            if known_statuses else 0
        )

        costs = [
            cost for record in records
            if (cost := get_cost(record)) is not None
        ]

        average = sum(costs) / len(costs) if costs else 0

        self.total_value.setText(str(total))
        self.success_value.setText(f"{success_rate:.1f}%")
        self.average_value.setText(f"{average:.2f}")

        self.update_best_route(successful)
        self.update_cost_change(records)
        self.update_popular_route(records)
        self.update_expensive_scenario(records)
        self.update_charts(records)
        self.update_history_table(records)
        self.update_insights(records, costs, average)
        self.update_anomaly_detection(records, costs)
        self.update_comparison_options(records)
        self.update_ai_recommendations(records)

    def update_best_route(self, records):
        valid = [
            (record, get_cost(record))
            for record in records
            if get_cost(record) is not None
            and record.get("Bulunan_Rota", "").strip()
        ]

        if not valid:
            self.best_route_text.setText(
                "No successful route with a valid cost has been recorded yet."
            )
            return

        record, cost = min(valid, key=lambda item: item[1])

        self.best_route_text.setText(
            f"LOWEST RECORDED COST: {cost:.2f}    |    "
            f"ROUTE: {record.get('Bulunan_Rota', '--')}    |    "
            f"START: {record.get('Baslangic', '--')}    |    "
            f"TARGET: {record.get('Hedef', '--')}    |    "
            f"SCENARIO: {record.get('Senaryo', '--')}    |    "
            f"DATE: {record.get('Tarih', '--')}"
        )

    def update_cost_change(self, records):
        dated = sorted(
            [
                (get_date(record), get_cost(record))
                for record in records
                if get_date(record) is not None
                and get_cost(record) is not None
            ],
            key=lambda item: item[0]
        )

        if len(dated) < 2 or dated[0][1] == 0:
            self.cost_change_value.setText("--")
            return

        change = (
            (dated[-1][1] - dated[0][1])
            / abs(dated[0][1])
        ) * 100

        self.cost_change_value.setText(f"{change:+.1f}%")

    def update_popular_route(self, records):
        routes = [
            record.get("Bulunan_Rota", "").strip()
            for record in records
            if record.get("Bulunan_Rota", "").strip()
        ]

        if not routes:
            self.popular_route_value.setText("--")
            return

        route, count = Counter(routes).most_common(1)[0]
        self.popular_route_value.setText(f"{route} ({count})")

    def update_expensive_scenario(self, records):
        groups = defaultdict(list)

        for record in records:
            cost = get_cost(record)
            scenario = record.get("Senaryo", "").upper()

            if cost is not None and scenario:
                groups[scenario].append(cost)

        if not groups:
            self.expensive_scenario_value.setText("--")
            return

        scenario = max(
            groups,
            key=lambda key: sum(groups[key]) / len(groups[key])
        )

        self.expensive_scenario_value.setText(
            scenario.replace("_", " ")
        )

    def update_charts(self, records):
        dated = sorted(
            [
                (get_date(record), get_cost(record))
                for record in records
                if get_date(record) is not None
                and get_cost(record) is not None
            ],
            key=lambda item: item[0]
        )

        dated = dated[-12:]

        self.cost_chart.set_data([
            (date.strftime("%d.%m %H:%M"), cost)
            for date, cost in dated
        ])

        scenario_groups = defaultdict(list)

        for record in records:
            cost = get_cost(record)
            scenario = record.get("Senaryo", "").replace("_", " ")

            if cost is not None and scenario:
                scenario_groups[scenario].append(cost)

        scenario_data = [
            (scenario, sum(values) / len(values))
            for scenario, values in sorted(scenario_groups.items())
        ]

        self.scenario_chart.set_data(scenario_data)

    def update_history_table(self, records):
        self.history_table.setRowCount(0)

        for record in reversed(records[-200:]):
            row = self.history_table.rowCount()
            self.history_table.insertRow(row)

            values = [
                record.get("Tarih", ""),
                record.get("Baslangic", ""),
                record.get("Hedef", ""),
                record.get("Senaryo", ""),
                record.get("Bulunan_Rota", ""),
                (
                    f"{get_cost(record):.2f}"
                    if get_cost(record) is not None else "--"
                ),
                record.get(STATUS_KEY, "")
            ]

            for column, value in enumerate(values):
                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

                if column == 6:
                    self.set_status_color(item, value)

                self.history_table.setItem(row, column, item)

    @staticmethod
    def set_status_color(item, value):
        status = str(value).upper()

        if status == SUCCESS_STATUS:
            item.setForeground(QColor(GREEN))
        elif status == "FAILED":
            item.setForeground(QColor(RED))

    def update_insights(self, records, costs, average):
        lines = [
            f"Total calculations in selected period: {len(records)}",
            f"Valid cost records: {len(costs)}",
            f"Average route cost: {average:.2f}"
        ]

        if costs:
            lines.append(f"Lowest recorded cost: {min(costs):.2f}")
            lines.append(f"Highest recorded cost: {max(costs):.2f}")

        dated = sorted(
            [
                (get_date(record), get_cost(record))
                for record in records
                if get_date(record) is not None
                and get_cost(record) is not None
            ],
            key=lambda item: item[0]
        )

        self.append_cost_change_insight(lines, dated)
        self.insight_text.setPlainText("\n".join(lines))

    @staticmethod
    def append_cost_change_insight(lines, dated):
        if len(dated) < 2 or dated[0][1] == 0:
            return

        change = (
            (dated[-1][1] - dated[0][1])
            / abs(dated[0][1])
        ) * 100

        if change < 0:
            lines.append(
                f"Recorded route cost decreased by {abs(change):.1f}%."
            )
        elif change > 0:
            lines.append(
                f"Recorded route cost increased by {change:.1f}%."
            )
        else:
            lines.append("First and latest recorded costs are equal.")

    # --------------------------------------------------
    # ANOMALY DETECTION
    # --------------------------------------------------

    @staticmethod
    def calculate_mad_threshold(costs):
        median = statistics.median(costs)
        deviations = [abs(value - median) for value in costs]
        mad = statistics.median(deviations)

        if mad > 0:
            return median, median + 3 * 1.4826 * mad

        ordered = sorted(costs)
        q1 = ordered[len(ordered) // 4]
        q3 = ordered[(3 * len(ordered)) // 4]

        return median, q3 + 1.5 * (q3 - q1)

    def update_anomaly_detection(self, records, costs):
        if len(costs) < 4:
            self.show_insufficient_anomaly_data()
            return

        median, threshold = self.calculate_mad_threshold(costs)
        anomalies = self.find_cost_anomalies(records, threshold)

        self.update_anomaly_status(len(anomalies))

        lines = [
            f"Statistical reference median: {median:.2f}",
            f"High-cost threshold: {threshold:.2f}",
            ""
        ]

        lines.extend(
            anomalies if anomalies
            else ["No unusually high route costs detected."]
        )

        self.anomaly_text.setPlainText("\n".join(lines))

    def show_insufficient_anomaly_data(self):
        self.anomaly_status.setText("INSUFFICIENT DATA")
        self.anomaly_status.setStyleSheet(
            f"color: {YELLOW}; font-weight: bold;"
        )
        self.anomaly_text.setPlainText(
            "At least four valid route-cost records are required "
            "for statistical anomaly detection."
        )

    @staticmethod
    def find_cost_anomalies(records, threshold):
        anomalies = []

        for record in records:
            cost = get_cost(record)

            if cost is not None and cost > threshold:
                anomalies.append(
                    f"HIGH COST: {record.get('Baslangic', '?')} -> "
                    f"{record.get('Hedef', '?')} | "
                    f"Route: {record.get('Bulunan_Rota', '?')} | "
                    f"Cost: {cost:.2f} | "
                    f"Scenario: {record.get('Senaryo', '?')}"
                )

        return anomalies

    def update_anomaly_status(self, anomaly_count):
        if anomaly_count:
            self.anomaly_status.setText(
                f"WARNING: {anomaly_count} COST ANOMALIES DETECTED"
            )
            self.anomaly_status.setStyleSheet(
                f"color: {RED}; font-weight: bold;"
            )
        else:
            self.anomaly_status.setText(
                "NO SIGNIFICANT ANOMALY DETECTED"
            )
            self.anomaly_status.setStyleSheet(
                f"color: {GREEN}; font-weight: bold;"
            )

    # --------------------------------------------------
    # SCENARIO COMPARISON
    # --------------------------------------------------

    def update_comparison_options(self, records):
        old_start = self.compare_start.currentText()
        old_target = self.compare_target.currentText()

        starts = sorted({
            str(record.get("Baslangic", "")).strip().upper()
            for record in records
            if record.get("Baslangic", "").strip()
        })

        targets = sorted({
            str(record.get("Hedef", "")).strip().upper()
            for record in records
            if record.get("Hedef", "").strip()
        })

        self.compare_start.blockSignals(True)
        self.compare_target.blockSignals(True)

        self.compare_start.clear()
        self.compare_target.clear()

        self.compare_start.addItems(starts)
        self.compare_target.addItems(targets)

        if old_start in starts:
            self.compare_start.setCurrentText(old_start)

        if old_target in targets:
            self.compare_target.setCurrentText(old_target)

        self.compare_start.blockSignals(False)
        self.compare_target.blockSignals(False)

    def compare_scenarios(self):
        start = self.compare_start.currentText().strip().upper()
        target = self.compare_target.currentText().strip().upper()

        if not self.validate_comparison_selection(start, target):
            return

        matching = self.get_matching_comparison_records(start, target)
        scenario_groups = self.group_comparison_records(matching)

        self.comparison_table.setRowCount(0)
        averages = self.populate_comparison_table(scenario_groups)

        self.update_comparison_summary(start, target, averages)

    def validate_comparison_selection(self, start, target):
        if not start or not target:
            QMessageBox.information(
                self,
                "Scenario Comparison",
                "There are not enough start and destination records."
            )
            return False

        if start == target:
            QMessageBox.warning(
                self,
                "Scenario Comparison",
                "Start and destination cannot be the same."
            )
            return False

        return True

    def get_matching_comparison_records(self, start, target):
        return [
            record for record in self.period_records
            if str(record.get("Baslangic", "")).strip().upper() == start
            and str(record.get("Hedef", "")).strip().upper() == target
            and str(record.get(STATUS_KEY, "")).strip().upper()
            == SUCCESS_STATUS
            and get_cost(record) is not None
        ]

    @staticmethod
    def group_comparison_records(records):
        scenario_groups = defaultdict(list)

        for record in records:
            scenario = record.get("Senaryo", "").strip().upper()
            scenario_groups[scenario].append(get_cost(record))

        return scenario_groups

    def populate_comparison_table(self, scenario_groups):
        averages = {}

        for scenario in SCENARIOS:
            values = scenario_groups.get(scenario, [])

            if not values:
                continue

            average = sum(values) / len(values)
            averages[scenario] = average

            row = self.comparison_table.rowCount()
            self.comparison_table.insertRow(row)

            display = [
                scenario.replace("_", " "),
                f"{average:.2f}",
                str(len(values)),
                f"{min(values):.2f}",
                f"{max(values):.2f}"
            ]

            self.insert_comparison_row(row, display)

        return averages

    def insert_comparison_row(self, row, display):
        for column, value in enumerate(display):
            item = QTableWidgetItem(value)
            item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            if column == 0:
                item.setForeground(QColor(BLUE))

            self.comparison_table.setItem(row, column, item)

    def update_comparison_summary(self, start, target, averages):
        if not averages:
            self.comparison_text.setText(
                f"No successful historical comparisons found "
                f"for {start} -> {target}."
            )
            return

        best = min(averages, key=averages.get)
        worst = max(averages, key=averages.get)

        if len(averages) == 1:
            message = self.build_single_scenario_message(best, averages)
        else:
            message = self.build_multiple_scenario_message(
                best, worst, averages
            )

        self.comparison_text.setText(message)

    @staticmethod
    def build_single_scenario_message(best, averages):
        return (
            f"Only one scenario has recorded results: "
            f"{best.replace('_', ' ')} ({averages[best]:.2f}). "
            "More scenario calculations are required."
        )

    @staticmethod
    def build_multiple_scenario_message(best, worst, averages):
        difference = averages[worst] - averages[best]

        return (
            f"LOWEST RECORDED AVERAGE: "
            f"{best.replace('_', ' ')} ({averages[best]:.2f})\n"
            f"HIGHEST RECORDED AVERAGE: "
            f"{worst.replace('_', ' ')} ({averages[worst]:.2f})\n"
            f"RECORDED COST DIFFERENCE: {difference:.2f}"
        )

    # --------------------------------------------------
    # AI RECOMMENDATIONS
    # --------------------------------------------------

    def read_ai_predictions(self):
        predictions = {}

        if not os.path.exists(PREDICTION_FILE):
            return predictions, None

        try:
            with open(
                PREDICTION_FILE,
                "r",
                encoding="utf-8"
            ) as file:
                for line in file:
                    self.read_prediction_line(line, predictions)

            modified = datetime.fromtimestamp(
                os.path.getmtime(PREDICTION_FILE)
            )

            return predictions, modified

        except (OSError, ValueError):
            return {}, None

    @staticmethod
    def read_prediction_line(line, predictions):
        parts = line.strip().split(";")

        if len(parts) != 2:
            return

        road = parts[0].strip().upper()

        try:
            value = float(parts[1].strip().replace(",", "."))
        except ValueError:
            return

        if road.startswith("R"):
            predictions[road] = value

    def update_ai_recommendations(self, records):
        predictions, prediction_date = self.read_ai_predictions()

        if not predictions:
            self.show_ai_data_unavailable()
            return

        self.show_ai_data_loaded()

        groups = self.build_ai_route_groups(records, predictions)
        lines = self.build_prediction_report(predictions, prediction_date)

        recommendation_count = self.append_ai_recommendations(
            lines, groups
        )

        if recommendation_count == 0:
            lines.extend([
                "Not enough historical alternative routes are available.",
                "Calculate the same start and destination under "
                "different scenarios to build comparison data."
            ])

        lines.extend(self.get_ai_method_description())
        self.ai_text.setPlainText("\n".join(lines))

    def show_ai_data_unavailable(self):
        self.ai_status.setText(
            "AI PREDICTION DATA UNAVAILABLE"
        )
        self.ai_status.setStyleSheet(
            f"color: {YELLOW}; font-weight: bold;"
        )
        self.ai_text.setPlainText(
            "Gradient Boosting prediction data could not be read.\n\n"
            "Run the SmartFlow AI prediction process first."
        )

    def show_ai_data_loaded(self):
        self.ai_status.setText(
            "GRADIENT BOOSTING PREDICTIONS LOADED"
        )
        self.ai_status.setStyleSheet(
            f"color: {GREEN}; font-weight: bold;"
        )

    def build_ai_route_groups(self, records, predictions):
        groups = defaultdict(list)

        for record in records:
            if not self.is_successful_ai_record(record):
                continue

            route_data = self.get_ai_record_data(record)

            if route_data is None:
                continue

            route, cost, start, target, scenario = route_data
            roads = get_route_roads(route)

            available = [
                predictions[road]
                for road in roads
                if road in predictions
            ]

            if not available:
                continue

            density = sum(available) / len(available)

            groups[(start, target, scenario)].append({
                "route": route,
                "cost": cost,
                "density": density,
                "score": cost + density * 0.5,
                "count": 1
            })

        return groups

    @staticmethod
    def is_successful_ai_record(record):
        return (
            str(record.get(STATUS_KEY, "")).upper()
            == SUCCESS_STATUS
        )

    @staticmethod
    def get_ai_record_data(record):
        cost = get_cost(record)
        route = record.get("Bulunan_Rota", "").strip()
        start = record.get("Baslangic", "").strip().upper()
        target = record.get("Hedef", "").strip().upper()
        scenario = record.get("Senaryo", "").strip().upper()

        if cost is None or not all([route, start, target, scenario]):
            return None

        return route, cost, start, target, scenario

    @staticmethod
    def build_prediction_report(predictions, prediction_date):
        lines = [
            "CURRENT GRADIENT BOOSTING ROAD PREDICTIONS:",
            ""
        ]

        for road in sorted(predictions):
            lines.append(
                f"{road}: {predictions[road]:.2f}/100"
            )

        if prediction_date:
            lines.extend([
                "",
                "Prediction file updated: "
                + prediction_date.strftime("%d.%m.%Y %H:%M:%S")
            ])

        lines.extend(["", "HISTORICAL ROUTE RECOMMENDATIONS:"])

        return lines

    def append_ai_recommendations(self, lines, groups):
        recommendation_count = 0

        for group_key, options in groups.items():
            candidates = self.aggregate_route_candidates(options)

            if len(candidates) < 2:
                continue

            self.append_recommendation_details(
                lines, group_key, candidates
            )

            recommendation_count += 1

            if recommendation_count >= 3:
                break

        return recommendation_count

    @staticmethod
    def aggregate_route_candidates(options):
        route_groups = defaultdict(list)

        for option in options:
            route_groups[option["route"]].append(option)

        candidates = []

        for route, route_options in route_groups.items():
            average_cost = sum(
                item["cost"] for item in route_options
            ) / len(route_options)

            average_density = sum(
                item["density"] for item in route_options
            ) / len(route_options)

            candidates.append({
                "route": route,
                "cost": average_cost,
                "density": average_density,
                "score": average_cost + average_density * 0.5,
                "count": len(route_options)
            })

        candidates.sort(key=lambda item: item["score"])
        return candidates

    @staticmethod
    def append_recommendation_details(lines, group_key, candidates):
        best = candidates[0]
        second = candidates[1]

        lines.extend([
            "",
            f"{group_key[0]} -> {group_key[1]} | "
            f"{group_key[2].replace('_', ' ')}",
            f"Recommended recorded route: {best['route']}",
            f"Historical average cost: {best['cost']:.2f}",
            f"Average predicted road density: "
            f"{best['density']:.2f}/100",
            f"Evaluation score: {best['score']:.2f}",
            f"Historical calculations: {best['count']}",
            f"Score difference from next candidate: "
            f"{second['score'] - best['score']:.2f}"
        ])

    @staticmethod
    def get_ai_method_description():
        return [
            "",
            "METHOD: Historical average route cost + "
            "0.5 x average Gradient Boosting road-density prediction.",
            "This is an explainable recommendation score, "
            "not a separately trained machine-learning model."
        ]

    # --------------------------------------------------
    # EXPORT
    # --------------------------------------------------

    def export_csv(self):
        if not self.all_records:
            QMessageBox.information(
                self,
                "Export CSV",
                "There are no records to export."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Route History",
            "SmartFlow_Route_History.csv",
            "CSV Files (*.csv)"
        )

        if not path:
            return

        if not path.lower().endswith(".csv"):
            path += ".csv"

        try:
            fieldnames = [
                "Tarih", "Baslangic", "Hedef", "Senaryo",
                "Bulunan_Rota", "Toplam_Maliyet", STATUS_KEY
            ]

            with open(
                path,
                "w",
                newline="",
                encoding="utf-8-sig"
            ) as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=fieldnames,
                    delimiter=";",
                    extrasaction="ignore"
                )
                writer.writeheader()
                writer.writerows(self.all_records)

            QMessageBox.information(
                self,
                "Export CSV",
                "CSV report exported successfully."
            )

        except (OSError, csv.Error) as error:
            QMessageBox.warning(
                self,
                "Export Error",
                str(error)
            )

    @staticmethod
    def build_pdf_html(records):
        columns = [
            "Tarih", "Baslangic", "Hedef", "Senaryo",
            "Bulunan_Rota", "Toplam_Maliyet", STATUS_KEY
        ]

        successful = sum(
            1 for record in records
            if str(record.get(STATUS_KEY, "")).upper() == SUCCESS_STATUS
        )

        failed = sum(
            1 for record in records
            if str(record.get(STATUS_KEY, "")).upper() == "FAILED"
        )

        costs = [
            cost for record in records
            if (cost := get_cost(record)) is not None
        ]

        average = sum(costs) / len(costs) if costs else 0

        rows = "".join(
            "<tr>"
            + "".join(
                f"<td>{html.escape(str(record.get(key, '')))}</td>"
                for key in columns
            )
            + "</tr>"
            for record in reversed(records)
        )

        best_record = min(
            (
                record for record in records
                if get_cost(record) is not None
                and record.get("Bulunan_Rota", "").strip()
            ),
            key=lambda record: get_cost(record),
            default=None
        )

        best_route = (
            f"{best_record.get('Bulunan_Rota')} "
            f"({get_cost(best_record):.2f})"
            if best_record else "No recorded route"
        )

        return f"""
        <html>
        <head>
        <style>
            body {{ font-family: Arial; color: #142b42; }}
            h1 {{ color: #087eb5; }}
            h2 {{ color: #087eb5; margin-top: 25px; }}
            table {{ width: 100%; border-collapse: collapse; font-size: 9px; }}
            th {{ background: #142b42; color: white; padding: 7px; }}
            td {{ border: 1px solid #cbd6e0; padding: 6px; }}
            .summary {{ background: #eaf5fc; padding: 12px; }}
        </style>
        </head>
        <body>
            <h1>SMARTFLOW AI</h1>
            <h2>ROUTE PERFORMANCE REPORT</h2>
            <div class="summary">
                <b>Total calculations:</b> {len(records)}<br>
                <b>Successful:</b> {successful}<br>
                <b>Failed:</b> {failed}<br>
                <b>Average cost:</b> {average:.2f}<br>
                <b>Best recorded route:</b> {html.escape(best_route)}<br>
            </div>
            <h2>HISTORICAL ROUTE DECISIONS</h2>
            <table>
                <tr>
                    <th>Date</th><th>Start</th><th>Target</th>
                    <th>Scenario</th><th>Route</th>
                    <th>Cost</th><th>Status</th>
                </tr>
                {rows}
            </table>
        </body>
        </html>
        """

    def export_pdf(self):
        if not self.all_records:
            QMessageBox.information(
                self,
                "Export PDF",
                "There are no records to export."
            )
            return

        path, _ = QFileDialog.getSaveFileName(
            self,
            "Export PDF Report",
            "SmartFlow_Route_Performance_Report.pdf",
            "PDF Files (*.pdf)"
        )

        if not path:
            return

        if not path.lower().endswith(".pdf"):
            path += ".pdf"

        try:
            document = QTextDocument()
            document.setHtml(self.build_pdf_html(self.all_records))

            printer = QPrinter(
                QPrinter.PrinterMode.HighResolution
            )
            printer.setOutputFormat(
                QPrinter.OutputFormat.PdfFormat
            )
            printer.setOutputFileName(path)
            document.print(printer)

            QMessageBox.information(
                self,
                "PDF Export",
                "Performance report created successfully."
            )

        except (OSError, RuntimeError, ValueError) as error:
            QMessageBox.warning(
                self,
                "PDF Export Error",
                str(error)
            )
