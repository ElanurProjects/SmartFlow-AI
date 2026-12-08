
import os
import re
import json
import shutil
import subprocess
import traceback

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QPlainTextEdit,
    QGridLayout, QComboBox, QTableWidget,
    QTableWidgetItem, QHeaderView
)

from PySide6.QtCore import Qt, QRectF, QTimer
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont
)


BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

ROUTE_DIR = os.path.join(BASE_DIR, "route_engine")
DATA_DIR = os.path.join(BASE_DIR, "data")

SOURCE_PATH = os.path.join(
    ROUTE_DIR, "traffic_sorting.cpp"
)

EXE_PATH = os.path.join(
    ROUTE_DIR, "traffic_sorting.exe"
)

LIVE_FILE = os.path.join(
    DATA_DIR, "live_traffic.json"
)

PREDICTION_FILE = os.path.join(
    DATA_DIR, "ai_prediction.txt"
)

LIVE_INPUT_FILE = os.path.join(
    DATA_DIR, "live_sort_input.tsv"
)

BG = "#07111f"
PANEL = "#0b1a2b"
BORDER = "#1b3852"
CYAN = "#38d5ff"
TEXT = "#e8f3fc"
MUTED = "#7891aa"
GREEN = "#25d69a"
RED = "#ff5d70"
ORANGE = "#f6ad45"
FONT_FAMILY = "Segoe UI"


class MetricChart(QWidget):

    def __init__(self, title, metric_key):
        super().__init__()

        self.title = title
        self.metric_key = metric_key
        self.results = {}

        self.setMinimumHeight(210)

    def set_results(self, results):
        self.results = results
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor(PANEL)
        )

        painter.setPen(QColor(TEXT))
        painter.setFont(
            QFont(FONT_FAMILY, 10, QFont.Weight.Bold)
        )

        painter.drawText(18, 25, self.title)

        if not self.results:
            painter.setPen(QColor(MUTED))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "Run benchmark to display chart"
            )
            return

        names = [
            "Quick Sort",
            "Heap Sort",
            "Selection Sort"
        ]

        values = [
            self.results.get(name, {}).get(
                self.metric_key, 0
            )
            for name in names
        ]

        max_value = max(max(values), 1)

        chart_left = 35
        chart_right = self.width() - 25
        chart_top = 55
        chart_bottom = self.height() - 38

        chart_height = chart_bottom - chart_top
        chart_width = chart_right - chart_left

        colors = [
            QColor("#38bdf8"),
            QColor("#a78bfa"),
            QColor("#25d69a")
        ]

        painter.setPen(QPen(QColor(BORDER), 1))

        for index in range(4):
            y = chart_bottom - (
                chart_height * index / 3
            )

            painter.drawLine(
                chart_left,
                int(y),
                chart_right,
                int(y)
            )

        slot_width = chart_width / 3
        bar_width = min(55, slot_width * 0.48)

        for index, name in enumerate(names):
            value = values[index]

            bar_height = (
                value / max_value
            ) * (chart_height - 12)

            x = (
                chart_left
                + slot_width * index
                + (slot_width - bar_width) / 2
            )

            y = chart_bottom - bar_height

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(colors[index]))

            painter.drawRoundedRect(
                QRectF(x, y, bar_width, bar_height),
                5, 5
            )

            painter.setPen(QColor(TEXT))
            painter.setFont(QFont(FONT_FAMILY, 8))

            value_text = self.format_metric_value(value)

            painter.drawText(
                QRectF(
                    x - 25, y - 23,
                    bar_width + 50, 20
                ),
                Qt.AlignmentFlag.AlignCenter,
                value_text
            )

            painter.setPen(QColor(MUTED))

            painter.drawText(
                QRectF(
                    chart_left + slot_width * index,
                    chart_bottom + 8,
                    slot_width, 22
                ),
                Qt.AlignmentFlag.AlignCenter,
                name
            )

    def format_metric_value(self, value):
        if self.metric_key == "time":
            return f"{value:.2f}"

        return f"{int(value):,}"


class TrafficSortingPage(QWidget):

    def __init__(self):
        super().__init__()

        self.source_path = SOURCE_PATH
        self.exe_path = EXE_PATH

        self.results_by_size = {}

        # LIVE CACHE
        self.live_cache_key = None
        self.live_cache_result = []
        self.cache_hits = 0
        self.cache_misses = 0

        self.last_live_update = None
        self.last_live_metrics = {}

        self.build_ui()

        # Check live feed every 3 seconds.
        self.live_timer = QTimer(self)
        self.live_timer.timeout.connect(
            self.refresh_live_traffic
        )
        self.live_timer.start(3000)

        # Initial live load.
        self.refresh_live_traffic()

    # --------------------------------------------------
    # STYLE
    # --------------------------------------------------

    def build_ui(self):
        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: {FONT_FAMILY};
            }}

            QFrame#panel {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}

            QPushButton {{
                background: #10334c;
                color: {CYAN};
                border: 1px solid {CYAN};
                border-radius: 8px;
                padding: 10px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: #164966;
            }}

            QPushButton:disabled {{
                color: #7891aa;
                border-color: #7891aa;
            }}

            QComboBox {{
                background: {PANEL};
                color: {TEXT};
                border: 1px solid {CYAN};
                border-radius: 6px;
                padding: 8px;
                min-width: 150px;
            }}

            QComboBox QAbstractItemView {{
                background: {PANEL};
                color: {TEXT};
                selection-background-color: #164966;
            }}

            QPlainTextEdit {{
                background: #06101c;
                color: {GREEN};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 10px;
                font-family: Consolas;
                font-size: 10px;
            }}

            QTableWidget {{
                background: #06101c;
                alternate-background-color: #0d2032;
                color: {TEXT};
                border: 1px solid {BORDER};
                gridline-color: {BORDER};
                selection-background-color: #164966;
            }}

            QHeaderView::section {{
                background: #102b42;
                color: {CYAN};
                padding: 9px;
                border: none;
                font-weight: bold;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 15, 20, 15)
        root.setSpacing(12)

        eyebrow = QLabel(
            "SMARTFLOW AI / ALGORITHM LABORATORY"
        )
        eyebrow.setStyleSheet(
            f"color:{CYAN};font-size:9px;font-weight:bold;"
        )

        title = QLabel("Traffic Sorting Center")
        title.setStyleSheet(
            "font-size:24px;font-weight:bold;"
        )

        subtitle = QLabel(
            "C++ Algorithm Benchmark, Live Risk Ranking & Cache"
        )
        subtitle.setStyleSheet(
            f"color:{MUTED};font-size:10px;"
        )

        root.addWidget(eyebrow)
        root.addWidget(title)
        root.addWidget(subtitle)

        self.build_benchmark_panel(root)
        self.build_benchmark_charts(root)
        self.build_benchmark_output(root)
        self.build_live_panel(root)

    # --------------------------------------------------
    # BENCHMARK UI
    # --------------------------------------------------

    def build_benchmark_panel(self, root):
        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 12, 15, 12)
        layout.setSpacing(10)

        header = QHBoxLayout()

        section = QLabel("ALGORITHM BENCHMARK")
        section.setStyleSheet("font-weight:bold;")

        self.status = QLabel("● READY")
        self.status.setStyleSheet(
            f"color:{GREEN};font-weight:bold;"
        )

        header.addWidget(section)
        header.addStretch()
        header.addWidget(self.status)

        layout.addLayout(header)

        description = QLabel(
            "Compare Quick Sort, Heap Sort and Selection Sort "
            "using identical synthetic datasets."
        )
        description.setStyleSheet(
            f"color:{MUTED};font-size:10px;"
        )

        layout.addWidget(description)

        self.run_button = QPushButton(
            "▶ RUN PERFORMANCE BENCHMARK"
        )
        self.run_button.clicked.connect(
            self.run_sorting
        )

        layout.addWidget(self.run_button)
        root.addWidget(panel)

        selector_layout = QHBoxLayout()

        selector_label = QLabel("DATASET SIZE")
        selector_label.setStyleSheet(
            f"color:{CYAN};font-weight:bold;font-size:10px;"
        )

        self.size_selector = QComboBox()
        self.size_selector.addItems([
            "100 Records",
            "1,000 Records",
            "5,000 Records",
            "10,000 Records"
        ])

        self.size_selector.currentIndexChanged.connect(
            self.update_selected_size
        )

        selector_layout.addWidget(selector_label)
        selector_layout.addStretch()
        selector_layout.addWidget(self.size_selector)

        root.addLayout(selector_layout)

    def build_benchmark_charts(self, root):
        charts = QGridLayout()
        charts.setSpacing(10)

        self.time_chart = MetricChart(
            "EXECUTION TIME (µs)", "time"
        )

        self.comparison_chart = MetricChart(
            "COMPARISON COUNT", "comparisons"
        )

        self.swap_chart = MetricChart(
            "SWAP COUNT", "swaps"
        )

        charts.addWidget(self.time_chart, 0, 0)
        charts.addWidget(self.comparison_chart, 0, 1)
        charts.addWidget(self.swap_chart, 1, 0, 1, 2)

        root.addLayout(charts)

    def build_benchmark_output(self, root):
        output_title = QLabel("BENCHMARK RESULTS")
        output_title.setStyleSheet(
            f"color:{CYAN};font-size:10px;font-weight:bold;"
        )

        root.addWidget(output_title)

        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMinimumHeight(150)
        self.output.setPlaceholderText(
            "Benchmark results will appear here..."
        )

        root.addWidget(self.output)

    # --------------------------------------------------
    # LIVE TRAFFIC UI
    # --------------------------------------------------

    def build_live_panel(self, root):
        panel = QFrame()
        panel.setObjectName("panel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(10)

        header = QHBoxLayout()

        title = QLabel("LIVE TRAFFIC RISK RANKING")
        title.setStyleSheet(
            f"color:{CYAN};font-size:14px;font-weight:bold;"
        )

        self.live_status = QLabel("● WAITING FOR FEED")
        self.live_status.setStyleSheet(
            f"color:{ORANGE};font-weight:bold;"
        )

        header.addWidget(title)
        header.addStretch()
        header.addWidget(self.live_status)

        layout.addLayout(header)

        description = QLabel(
            "TomTom traffic feed → Gradient Boosting AI "
            "→ C++ Quick Sort → cached ranking"
        )
        description.setStyleSheet(
            f"color:{MUTED};font-size:10px;"
        )

        layout.addWidget(description)

        metrics = QGridLayout()
        metrics.setSpacing(8)

        self.live_count_value = self.create_live_metric(
            metrics, "ROADS", "--", 0, 0
        )

        self.highest_risk_value = self.create_live_metric(
            metrics, "HIGHEST RISK", "--", 0, 1
        )

        self.cache_value = self.create_live_metric(
            metrics, "CACHE HITS", "0", 0, 2
        )

        self.sort_time_value = self.create_live_metric(
            metrics, "C++ SORT TIME", "--", 0, 3
        )

        layout.addLayout(metrics)

        self.live_table = QTableWidget(0, 7)
        self.live_table.setHorizontalHeaderLabels([
            "RANK",
            "ROAD",
            "AI RISK",
            "VEHICLES",
            "AVG SPEED",
            "STATUS",
            "SOURCE"
        ])

        self.live_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.live_table.verticalHeader().setVisible(False)
        self.live_table.setAlternatingRowColors(True)
        self.live_table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )
        self.live_table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        self.live_table.setMinimumHeight(230)

        layout.addWidget(self.live_table)

        footer = QHBoxLayout()

        self.live_timestamp = QLabel(
            "Last update: waiting..."
        )
        self.live_timestamp.setStyleSheet(
            f"color:{MUTED};font-size:9px;"
        )

        self.cache_status = QLabel("CACHE: EMPTY")
        self.cache_status.setStyleSheet(
            f"color:{MUTED};font-size:9px;font-weight:bold;"
        )

        refresh_button = QPushButton("⟳ REFRESH NOW")
        refresh_button.clicked.connect(
            self.refresh_live_traffic
        )

        footer.addWidget(self.live_timestamp)
        footer.addStretch()
        footer.addWidget(self.cache_status)
        footer.addWidget(refresh_button)

        layout.addLayout(footer)

        self.live_output = QPlainTextEdit()
        self.live_output.setReadOnly(True)
        self.live_output.setMaximumHeight(105)
        self.live_output.setPlaceholderText(
            "Live sorting diagnostics..."
        )

        layout.addWidget(self.live_output)

        root.addWidget(panel)

    def create_live_metric(self, layout, title, value, row, column):
        card = QFrame()
        card.setObjectName("panel")
        card.setMinimumHeight(65)

        box = QVBoxLayout(card)
        box.setContentsMargins(10, 7, 10, 7)
        box.setSpacing(4)

        label = QLabel(title)
        label.setStyleSheet(
            f"color:{MUTED};font-size:8px;font-weight:bold;"
        )

        value_label = QLabel(value)
        value_label.setStyleSheet(
            f"color:{CYAN};font-size:15px;font-weight:bold;"
        )

        box.addWidget(label)
        box.addWidget(value_label)

        layout.addWidget(card, row, column)

        return value_label

    # --------------------------------------------------
    # COMPILER
    # --------------------------------------------------

    def ensure_compiled(self):
        if not os.path.isfile(self.source_path):
            raise FileNotFoundError(
                "traffic_sorting.cpp not found:\n"
                + self.source_path
            )

        compiler = shutil.which("g++")

        if not compiler:
            raise RuntimeError(
                "G++ compiler not found in PATH."
            )

        needs_compile = (
            not os.path.isfile(self.exe_path)
            or os.path.getmtime(self.source_path)
            > os.path.getmtime(self.exe_path)
        )

        if not needs_compile:
            return

        result = subprocess.run(
            [
                compiler,
                self.source_path,
                "-std=c++17",
                "-O2",
                "-o",
                self.exe_path
            ],
            cwd=ROUTE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=40
        )

        if result.returncode != 0:
            raise RuntimeError(
                "C++ COMPILATION ERROR:\n"
                + result.stderr
            )

    # --------------------------------------------------
    # BENCHMARK
    # --------------------------------------------------

    def parse_results(self, output):
        results = {}

        pattern = re.compile(
            r"^\s*(Quick Sort|Heap Sort|Selection Sort)"
            r"\s+(\d+)\s+(\d+)\s+(\d+)\s+"
            r"([\d.]+)\s+(PASS|FAIL)\s*$",
            re.MULTILINE
        )

        for match in pattern.finditer(output):
            name = match.group(1)
            size = int(match.group(2))

            if size not in results:
                results[size] = {}

            results[size][name] = {
                "size": size,
                "comparisons": int(match.group(3)),
                "swaps": int(match.group(4)),
                "time": float(match.group(5)),
                "validation": match.group(6)
            }

        return results

    def update_selected_size(self, index=None):
        size_options = [100, 1000, 5000, 10000]

        selected_index = self.size_selector.currentIndex()

        if selected_index < 0:
            return

        selected_size = size_options[selected_index]

        results = self.results_by_size.get(
            selected_size, {}
        )

        if len(results) != 3:
            return

        self.time_chart.set_results(results)
        self.comparison_chart.set_results(results)
        self.swap_chart.set_results(results)

    def run_sorting(self):
        self.run_button.setEnabled(False)
        self.output.clear()

        self.status.setText("● COMPILING")
        self.status.setStyleSheet(
            f"color:{CYAN};font-weight:bold;"
        )

        try:
            self.execute_benchmark()

        except Exception:
            self.show_benchmark_error()

        finally:
            self.run_button.setEnabled(True)

    def execute_benchmark(self):
        self.ensure_compiled()

        self.status.setText("● RUNNING")

        result = subprocess.run(
            [self.exe_path],
            cwd=ROUTE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90
        )

        if result.returncode != 0:
            raise RuntimeError(
                "EXECUTION ERROR:\n" + result.stderr
            )

        output = result.stdout

        self.results_by_size = self.parse_results(output)

        self.validate_benchmark_results(output)
        self.display_benchmark_results(output)

    def validate_benchmark_results(self, output):
        expected_sizes = [100, 1000, 5000, 10000]

        for size in expected_sizes:
            if (
                size not in self.results_by_size
                or len(self.results_by_size[size]) != 3
            ):
                raise RuntimeError(
                    f"Benchmark results missing for "
                    f"{size} records.\n\n{output}"
                )

    def display_benchmark_results(self, output):
        self.size_selector.blockSignals(True)
        self.size_selector.setCurrentIndex(3)
        self.size_selector.blockSignals(False)

        self.update_selected_size()
        self.output.setPlainText(output)

        all_passed = all(
            item["validation"] == "PASS"
            for dataset in self.results_by_size.values()
            for item in dataset.values()
        )

        if all_passed:
            self.status.setText("● ALL TESTS PASSED")
            self.status.setStyleSheet(
                f"color:{GREEN};font-weight:bold;"
            )
        else:
            self.status.setText("● VALIDATION WARNING")
            self.status.setStyleSheet(
                f"color:{RED};font-weight:bold;"
            )

    def show_benchmark_error(self):
        self.output.setPlainText(
            "EXECUTION ERROR\n\n"
            + traceback.format_exc()
        )

        self.status.setText("● ERROR")
        self.status.setStyleSheet(
            f"color:{RED};font-weight:bold;"
        )

    # --------------------------------------------------
    # LIVE DATA READING
    # --------------------------------------------------

    def read_ai_predictions(self):
        predictions = {}

        if not os.path.isfile(PREDICTION_FILE):
            return predictions

        try:
            with open(
                PREDICTION_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                for line in file:
                    self.add_prediction_line(
                        predictions, line
                    )

        except (OSError, ValueError):
            return {}

        return predictions

    @staticmethod
    def add_prediction_line(predictions, line):
        parts = line.strip().split(";")

        if len(parts) != 2:
            return

        road = parts[0].strip().upper()

        try:
            risk = float(
                parts[1].strip().replace(",", ".")
            )
        except ValueError:
            return

        if road.startswith("R"):
            predictions[road] = max(
                0.0, min(100.0, risk)
            )

    def read_live_data(self):
        if not os.path.isfile(LIVE_FILE):
            raise FileNotFoundError(
                "Live traffic file not found:\n"
                + LIVE_FILE
            )

        with open(
            LIVE_FILE,
            "r",
            encoding="utf-8"
        ) as file:
            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError(
                "live_traffic.json must contain a JSON array."
            )

        ai_predictions = self.read_ai_predictions()
        unique_roads = {}

        for item in records:
            road_record = self.build_live_road_record(
                item, ai_predictions
            )

            if road_record is not None:
                unique_roads[road_record["road"]] = road_record

        if not unique_roads:
            raise ValueError(
                "No valid road records were found."
            )

        return list(unique_roads.values())

    def build_live_road_record(self, item, ai_predictions):
        if not isinstance(item, dict):
            return None

        road = str(
            item.get("road", "")
        ).strip().upper()

        if not road:
            return None

        risk = self.resolve_road_risk(
            item, road, ai_predictions
        )

        return {
            "road": road,
            "risk": risk,
            "vehicles": self.parse_vehicle_count(item),
            "speed": self.parse_average_speed(item),
            "status": str(
                item.get("status", "UNKNOWN")
            ),
            "source": str(
                item.get("source", "UNKNOWN")
            ),
            "timestamp": str(
                item.get("timestamp", "")
            )
        }

    def resolve_road_risk(self, item, road, ai_predictions):
        # PRIORITY 1: Gradient Boosting AI prediction.
        risk = ai_predictions.get(road)

        # PRIORITY 2: TomTom-derived traffic risk.
        if risk is None:
            risk = item.get("traffic_risk")

        # PRIORITY 3: Calculate risk from speed data.
        if risk is None:
            risk = self.calculate_speed_risk(item)

        try:
            risk = float(
                str(risk).replace(",", ".")
            )
        except (ValueError, TypeError):
            risk = 0

        return max(0.0, min(100.0, risk))

    @staticmethod
    def calculate_speed_risk(item):
        try:
            speed = float(item.get("average_speed", 0))
            free_flow = float(
                item.get("free_flow_speed", 0)
            )

            if free_flow > 0:
                return (1 - speed / free_flow) * 100

            return 0

        except (ValueError, TypeError):
            return 0

    @staticmethod
    def parse_vehicle_count(item):
        try:
            return int(
                float(item.get("vehicle_count", 0))
            )
        except (ValueError, TypeError):
            return 0

    @staticmethod
    def parse_average_speed(item):
        try:
            return float(
                item.get("average_speed", 0)
            )
        except (ValueError, TypeError):
            return 0

    # --------------------------------------------------
    # CACHE + C++ LIVE SORT
    # --------------------------------------------------

    @staticmethod
    def make_cache_key(roads):
        return tuple(
            sorted(
                (
                    item["road"],
                    round(item["risk"], 3)
                )
                for item in roads
            )
        )

    def run_cpp_live_sort(self, roads):
        self.write_live_sort_input(roads)
        self.ensure_compiled()

        result = subprocess.run(
            [
                self.exe_path,
                "--live",
                LIVE_INPUT_FILE
            ],
            cwd=ROUTE_DIR,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15
        )

        if result.returncode != 0:
            raise RuntimeError(
                "LIVE C++ SORTING ERROR:\n"
                + result.stderr
            )

        sorted_roads = self.parse_cpp_sorted_roads(
            result.stdout
        )

        if not sorted_roads:
            raise RuntimeError(
                "C++ returned no sorted traffic records.\n"
                + result.stdout
            )

        metrics = self.parse_cpp_metrics(result.stdout)

        return sorted_roads, metrics, result.stdout

    @staticmethod
    def write_live_sort_input(roads):
        os.makedirs(DATA_DIR, exist_ok=True)

        with open(
            LIVE_INPUT_FILE,
            "w",
            encoding="utf-8"
        ) as file:

            for item in roads:
                file.write(
                    f'{item["road"]}\t{item["risk"]:.4f}\n'
                )

    @staticmethod
    def parse_cpp_sorted_roads(output):
        sorted_roads = []
        inside_result = False

        for line in output.splitlines():
            line = line.strip()

            if line == "LIVE_SORT_BEGIN":
                inside_result = True
                continue

            if line == "LIVE_SORT_END":
                inside_result = False
                continue

            if not inside_result:
                continue

            if line == "ROAD\tRISK":
                continue

            parsed_road = TrafficSortingPage.parse_cpp_road_line(
                line
            )

            if parsed_road is not None:
                sorted_roads.append(parsed_road)

        return sorted_roads

    @staticmethod
    def parse_cpp_road_line(line):
        parts = line.split("\t")

        if len(parts) != 2:
            return None

        try:
            return {
                "road": parts[0],
                "risk": float(parts[1])
            }
        except ValueError:
            return None

    @staticmethod
    def parse_cpp_metrics(output):
        metrics = {}

        for line in output.splitlines():
            if "=" not in line:
                continue

            key, value = line.split("=", 1)
            metrics[key.strip()] = value.strip()

        return metrics

    # --------------------------------------------------
    # LIVE UPDATE
    # --------------------------------------------------

    def refresh_live_traffic(self):
        try:
            roads = self.read_live_data()
            cache_key = self.make_cache_key(roads)

            if cache_key == self.live_cache_key:
                self.handle_cache_hit(roads)
                return

            self.handle_cache_miss(roads, cache_key)

        except Exception as error:
            self.handle_live_error(error)

    def handle_cache_hit(self, roads):
        self.cache_hits += 1

        self.cache_status.setText(
            "CACHE: HIT / NO RECALCULATION"
        )
        self.cache_status.setStyleSheet(
            f"color:{GREEN};font-size:9px;font-weight:bold;"
        )

        self.live_status.setText(
            "● LIVE / CACHE ACTIVE"
        )
        self.live_status.setStyleSheet(
            f"color:{GREEN};font-weight:bold;"
        )

        self.cache_value.setText(
            str(self.cache_hits)
        )

        self.update_live_table(
            roads,
            self.live_cache_result
        )

        self.live_timestamp.setText(
            "Last check: " + self.current_feed_timestamp(roads)
        )

    def handle_cache_miss(self, roads, cache_key):
        # Input changed: invalidate old cache.
        self.cache_misses += 1

        self.live_status.setText(
            "● NEW DATA / SORTING"
        )
        self.live_status.setStyleSheet(
            f"color:{CYAN};font-weight:bold;"
        )

        sorted_roads, metrics, _ = (
            self.run_cpp_live_sort(roads)
        )

        self.live_cache_key = cache_key
        self.live_cache_result = sorted_roads
        self.last_live_metrics = metrics

        self.update_cache_miss_status()
        self.update_live_table(roads, sorted_roads)
        self.update_live_diagnostics(metrics, sorted_roads)
        self.update_live_timestamp(roads)

    def update_cache_miss_status(self):
        self.cache_status.setText(
            "CACHE: UPDATED / MISS"
        )
        self.cache_status.setStyleSheet(
            f"color:{CYAN};font-size:9px;font-weight:bold;"
        )

        self.cache_value.setText(
            str(self.cache_hits)
        )

        self.live_status.setText(
            "● LIVE SORT SUCCESS"
        )
        self.live_status.setStyleSheet(
            f"color:{GREEN};font-weight:bold;"
        )

    def update_live_diagnostics(self, metrics, sorted_roads):
        self.live_output.setPlainText(
            "C++ LIVE QUICK SORT\n"
            "------------------------------\n"
            f"Records: {metrics.get('RECORDS', '--')}\n"
            f"Comparisons: {metrics.get('COMPARISONS', '--')}\n"
            f"Swaps: {metrics.get('SWAPS', '--')}\n"
            f"Execution: {metrics.get('TIME_US', '--')} µs\n"
            f"Validation: {metrics.get('VALIDATION', '--')}\n"
            f"Cache misses: {self.cache_misses}\n"
            f"Cache hits: {self.cache_hits}"
        )

    def update_live_timestamp(self, roads):
        self.live_timestamp.setText(
            "Last feed update: "
            + self.current_feed_timestamp(roads)
        )

    def handle_live_error(self, error):
        self.live_status.setText(
            "● LIVE DATA ERROR"
        )
        self.live_status.setStyleSheet(
            f"color:{RED};font-weight:bold;"
        )

        self.cache_status.setText(
            "CACHE: NOT UPDATED"
        )
        self.cache_status.setStyleSheet(
            f"color:{RED};font-size:9px;font-weight:bold;"
        )

        self.live_output.setPlainText(str(error))

    @staticmethod
    def current_feed_timestamp(roads):
        timestamps = [
            item["timestamp"]
            for item in roads
            if item.get("timestamp")
        ]

        return (
            timestamps[0]
            if timestamps
            else "Timestamp unavailable"
        )

    # --------------------------------------------------
    # LIVE TABLE
    # --------------------------------------------------

    def update_live_table(self, roads, sorted_roads):
        road_lookup = {
            item["road"]: item
            for item in roads
        }

        self.live_table.setRowCount(0)

        for rank, sorted_item in enumerate(
            sorted_roads, start=1
        ):
            road_id = sorted_item["road"]
            original = road_lookup.get(road_id, {})

            row = self.live_table.rowCount()
            self.live_table.insertRow(row)

            values = [
                str(rank),
                road_id,
                f'{sorted_item["risk"]:.2f}/100',
                str(original.get("vehicles", 0)),
                f'{original.get("speed", 0):.1f} km/h',
                original.get("status", "UNKNOWN"),
                original.get("source", "UNKNOWN")
            ]

            for column, value in enumerate(values):
                cell = QTableWidgetItem(str(value))

                cell.setTextAlignment(
                    Qt.AlignmentFlag.AlignCenter
                )

                self.set_live_cell_color(
                    cell,
                    column,
                    value,
                    sorted_item
                )

                self.live_table.setItem(
                    row, column, cell
                )

        self.update_live_table_metrics(sorted_roads)

    @staticmethod
    def set_live_cell_color(cell, column, value, sorted_item):
        if column == 2:
            risk = sorted_item["risk"]

            if risk >= 80:
                cell.setForeground(QColor(RED))
            elif risk >= 60:
                cell.setForeground(QColor(ORANGE))
            elif risk >= 30:
                cell.setForeground(QColor(CYAN))
            else:
                cell.setForeground(QColor(GREEN))

        elif column == 0:
            cell.setForeground(QColor(CYAN))

        elif column == 6:
            source = str(value).upper()

            if "TOMTOM_REAL" in source:
                cell.setForeground(QColor(GREEN))
            else:
                cell.setForeground(QColor(ORANGE))

    def update_live_table_metrics(self, sorted_roads):
        self.live_count_value.setText(
            str(len(sorted_roads))
        )

        if sorted_roads:
            highest = sorted_roads[0]

            self.highest_risk_value.setText(
                f'{highest["road"]} / {highest["risk"]:.1f}'
            )
        else:
            self.highest_risk_value.setText("--")

        execution_time = self.last_live_metrics.get(
            "TIME_US", "--"
        )

        self.sort_time_value.setText(
            f"{execution_time} µs"
        )

    # --------------------------------------------------
    # CLEANUP
    # --------------------------------------------------

    def closeEvent(self, event):
        if hasattr(self, "live_timer"):
            self.live_timer.stop()

        super().closeEvent(event)
