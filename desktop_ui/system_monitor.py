import os
import sys
import platform
import shutil
import subprocess

from pathlib import Path
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QGridLayout, QPushButton
)
from PySide6.QtCore import Qt, QTimer


BG = "#07111f"
PANEL = "#0d1b2c"
BORDER = "#1b344d"
CYAN = "#32c5f4"
BLUE = "#168bd0"
GREEN = "#25d69a"
RED = "#ff5d70"
ORANGE = "#f6ad45"
PURPLE = "#a78bfa"
TEXT = "#e8f3fc"
MUTED = "#7891aa"
FONT_FAMILY = "Segoe UI"

STR_NOT_FOUND = "NOT FOUND"
STR_MARS_JAR = "Mars4_5.jar"


class SystemMonitor(QWidget):

    def __init__(self):
        super().__init__()

        self.base_dir = Path(__file__).resolve().parent.parent

        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: {FONT_FAMILY};
            }}
        """)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(25, 22, 25, 22)
        self.layout.setSpacing(17)

        # HEADER
        header = QHBoxLayout()
        title_area = QVBoxLayout()

        title = QLabel("SYSTEM MONITOR")
        title.setStyleSheet("""
            font-size: 26px;
            font-weight: bold;
            color: #e8f3fc;
        """)

        subtitle = QLabel(
            "Infrastructure diagnostics / AI runtime / processor integration"
        )
        subtitle.setStyleSheet(
            f"color: {MUTED}; font-size: 11px;"
        )

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.refresh_button = QPushButton("↻  REFRESH SYSTEM")
        self.refresh_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.refresh_button.setStyleSheet(f"""
            QPushButton {{
                background: #10263b;
                border: 1px solid {CYAN};
                color: {CYAN};
                padding: 11px 16px;
                border-radius: 8px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: #163b57;
            }}
        """)

        self.refresh_button.clicked.connect(self.refresh_status)
        header.addWidget(self.refresh_button)

        self.layout.addLayout(header)

        # OVERVIEW
        self.overview = QGridLayout()
        self.overview.setSpacing(12)

        self.total_label = QLabel("0")
        self.ready_label = QLabel("0")
        self.missing_label = QLabel("0")
        self.check_label = QLabel("--:--:--")

        self.add_metric(
            self.overview, 0, 0,
            "COMPONENTS TRACKED",
            self.total_label, CYAN
        )

        self.add_metric(
            self.overview, 0, 1,
            "READY COMPONENTS",
            self.ready_label, GREEN
        )

        self.add_metric(
            self.overview, 0, 2,
            "ISSUES DETECTED",
            self.missing_label, RED
        )

        self.add_metric(
            self.overview, 0, 3,
            "LAST DIAGNOSTIC",
            self.check_label, ORANGE
        )

        self.layout.addLayout(self.overview)

        # DIAGNOSTICS HEADER
        section_header = QHBoxLayout()

        section_title = QLabel("COMPONENT DIAGNOSTICS")
        section_title.setStyleSheet("""
            font-size: 15px;
            font-weight: bold;
            color: #e8f3fc;
        """)

        section_header.addWidget(section_title)
        section_header.addStretch()

        self.overall_status = QLabel(" INITIALIZING ")
        self.set_status_style(self.overall_status, ORANGE)

        section_header.addWidget(self.overall_status)
        self.layout.addLayout(section_header)

        # COMPONENT GRID
        self.component_grid = QGridLayout()
        self.component_grid.setSpacing(12)

        self.component_widgets = []

        components = [
            (
                "PYTHON AI ENGINE",
                "ai_engine/main.py",
                PURPLE,
                "AI prediction / processing engine"
            ),
            (
                "C++ ROUTE ENGINE",
                "route_engine/dijkstra.cpp",
                GREEN,
                "Graph / shortest-path computation"
            ),
            (
                "MIPS ASSEMBLY",
                "processor/traffic_risk.asm",
                ORANGE,
                "Processor logic / risk classification"
            ),
            (
                "PYTHON-ASSEMBLY BRIDGE",
                "ai_engine/assembly_bridge.py",
                CYAN,
                "Python AI predictions transferred to MIPS"
            ),
            (
                "AI PREDICTION DATA",
                "data/ai_prediction.txt",
                PURPLE,
                "Seven road risk predictions"
            ),
            (
                "TRAFFIC DATASET",
                "data/extended_traffic.csv",
                CYAN,
                "Traffic records / model input"
            ),
            (
                "DESKTOP INTERFACE",
                "desktop_ui/main.py",
                BLUE,
                "PySide6 graphical interface"
            )
        ]

        for i, (name, path, accent, desc) in enumerate(components):

            card, status, detail = self.create_component_card(
                name, path, accent, desc
            )

            self.component_grid.addWidget(
                card, i // 2, i % 2
            )

            self.component_widgets.append(
                (path, status, detail)
            )

        self.layout.addLayout(self.component_grid)

        # RUNTIME ENVIRONMENT
        environment_frame = QFrame()
        environment_frame.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}
        """)

        env_layout = QVBoxLayout(environment_frame)
        env_layout.setContentsMargins(18, 16, 18, 16)
        env_layout.setSpacing(12)

        env_title = QLabel("RUNTIME ENVIRONMENT")
        env_title.setStyleSheet(
            f"color: {CYAN}; font-weight: bold; font-size: 13px;"
        )

        env_layout.addWidget(env_title)

        env_grid = QGridLayout()
        env_grid.setSpacing(12)

        self.python_info = QLabel()
        self.os_info = QLabel()
        self.arch_info = QLabel()
        self.dataset_info = QLabel()
        self.java_info = QLabel()
        self.mars_info = QLabel()

        env_items = [
            ("PYTHON VERSION", self.python_info),
            ("OPERATING SYSTEM", self.os_info),
            ("SYSTEM ARCHITECTURE", self.arch_info),
            ("DATASET RECORDS", self.dataset_info),
            ("JAVA RUNTIME", self.java_info),
            ("MARS SIMULATOR", self.mars_info)
        ]

        for i, (name, value) in enumerate(env_items):

            item_layout = QVBoxLayout()

            label = QLabel(name)
            label.setStyleSheet(
                f"color: {MUTED}; font-size: 9px; font-weight: bold;"
            )

            value.setStyleSheet(
                "color: #e8f3fc; font-size: 12px; font-weight: bold;"
            )

            item_layout.addWidget(label)
            item_layout.addWidget(value)

            env_grid.addLayout(
                item_layout, i // 3, i % 3
            )

        env_layout.addLayout(env_grid)
        self.layout.addWidget(environment_frame)

        # FOOTER
        footer = QLabel(
            "LOCAL DIAGNOSTICS  •  AI + C++ + MIPS  •  5 SEC INTERVAL"
        )

        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)
        footer.setStyleSheet(f"""
            color: {MUTED};
            font-size: 9px;
            padding: 10px;
        """)

        self.layout.addWidget(footer)
        self.layout.addStretch()

        # AUTO REFRESH
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh_status)
        self.timer.start(5000)

        self.refresh_status()

    # METRIC CARD
    def add_metric(self, layout, row, col, name, value, accent):

        card = QFrame()
        card.setMinimumHeight(100)

        card.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(15, 13, 15, 13)
        card_layout.setSpacing(8)

        label = QLabel(name)
        label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: bold;"
        )

        value.setStyleSheet(
            f"color: {accent}; font-size: 22px; font-weight: bold;"
        )

        card_layout.addWidget(label)
        card_layout.addWidget(value)

        layout.addWidget(card, row, col)

    # COMPONENT CARD
    def create_component_card(self, name, path, accent, desc):

        card = QFrame()
        card.setMinimumHeight(125)

        card.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(8)

        top = QHBoxLayout()

        title = QLabel(name)
        title.setStyleSheet(
            f"color: {accent}; font-size: 12px; font-weight: bold;"
        )

        status = QLabel("CHECKING")
        self.set_status_style(status, ORANGE)

        top.addWidget(title)
        top.addStretch()
        top.addWidget(status)

        card_layout.addLayout(top)

        description = QLabel(desc)
        description.setStyleSheet(
            f"color: {TEXT}; font-size: 11px;"
        )

        card_layout.addWidget(description)

        path_label = QLabel(path)
        path_label.setWordWrap(True)
        path_label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        card_layout.addWidget(path_label)

        detail = QLabel("Waiting for diagnostic...")
        detail.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        card_layout.addWidget(detail)

        return card, status, detail

    # STATUS STYLE
    def set_status_style(self, label, color):

        label.setStyleSheet(f"""
            color: {color};
            border: 1px solid {color};
            border-radius: 5px;
            padding: 5px 10px;
            font-weight: bold;
            font-size: 9px;
        """)

    # MARS JAR DISCOVERY
    def find_mars(self):

        candidates = [
            Path.home() / "Downloads" / STR_MARS_JAR,
            Path.home() / "İndirilenler" / STR_MARS_JAR,
            self.base_dir / STR_MARS_JAR
        ]

        return next(
            (path for path in candidates if path.exists()),
            None
        )

    # DATASET RECORD COUNT
    def count_dataset_records(self, path):

        try:
            with open(path, "r", encoding="utf-8-sig") as file:
                return max(sum(1 for _ in file) - 1, 0)
        except Exception:
            return None

    # PREDICTION VALIDATION
    def validate_predictions(self, path):

        if not path.exists():
            return False, "Prediction file missing"

        try:
            roads = {}

            with open(path, "r", encoding="utf-8-sig") as file:

                for line in file:

                    line = line.strip()

                    if not line or ";" not in line:
                        continue

                    road, value = line.split(";", 1)

                    try:
                        risk = float(value.strip())
                    except ValueError:
                        continue

                    road = road.strip().upper()

                    if road in [f"R{i}" for i in range(1, 8)]:
                        if 0 <= risk <= 100:
                            roads[road] = risk

            if len(roads) == 7:
                return True, "7/7 valid road predictions"

            return False, f"{len(roads)}/7 valid road predictions"

        except Exception as error:
            return False, str(error)

    # HELPER: CHECK FILE COMPONENTS
    def check_file_components(self):
        available = 0
        missing = 0

        for path, status_label, detail_label in self.component_widgets:
            full_path = self.base_dir / path

            if full_path.exists():
                available += 1
                try:
                    size = full_path.stat().st_size
                    detail_label.setText(f"Available  •  {size:,} bytes")
                except OSError:
                    detail_label.setText("File available")

                status_label.setText("AVAILABLE")
                self.set_status_style(status_label, GREEN)
            else:
                missing += 1
                status_label.setText(STR_NOT_FOUND)
                self.set_status_style(status_label, RED)
                detail_label.setText("Required file not found")

        return available, missing

    # HELPER: CHECK PREDICTIONS
    def check_predictions(self):
        prediction_path = self.base_dir / "data" / "ai_prediction.txt"
        prediction_ok, prediction_message = self.validate_predictions(prediction_path)

        prediction_widget = next(
            (item for item in self.component_widgets if item[0] == "data/ai_prediction.txt"),
            None
        )

        if prediction_widget:
            _, status_label, detail_label = prediction_widget
            if prediction_ok:
                status_label.setText("VALID")
                self.set_status_style(status_label, GREEN)
            else:
                status_label.setText("INVALID DATA")
                self.set_status_style(status_label, RED)
            detail_label.setText(prediction_message)

        return prediction_ok

    # HELPER: CHECK RUNTIME ENV
    def check_runtime_environment(self):
        java_path = shutil.which("java")
        self.java_info.setText("AVAILABLE" if java_path else STR_NOT_FOUND)

        mars_path = self.find_mars()
        self.mars_info.setText("JAR FOUND" if mars_path else STR_NOT_FOUND)

        dataset_path = self.base_dir / "data" / "extended_traffic.csv"
        if dataset_path.exists():
            records = self.count_dataset_records(dataset_path)
            if records is None:
                self.dataset_info.setText("Read error")
            else:
                self.dataset_info.setText(f"{records:,} records")
        else:
            self.dataset_info.setText("Unavailable")

        self.python_info.setText(sys.version.split()[0])
        self.os_info.setText(platform.system() + " " + platform.release())
        self.arch_info.setText(platform.machine())

        return java_path is not None, mars_path is not None

    # HELPER: UPDATE OVERALL STATUS
    def update_overall_status(self, missing, integration_ready):
        if missing == 0 and integration_ready:
            self.overall_status.setText(" SYSTEM READY ")
            self.set_status_style(self.overall_status, GREEN)
        elif missing == 0:
            self.overall_status.setText(" CHECK RUNTIME ")
            self.set_status_style(self.overall_status, ORANGE)
        else:
            self.overall_status.setText(" CHECK REQUIRED ")
            self.set_status_style(self.overall_status, RED)

    # MAIN DIAGNOSTICS
    def refresh_status(self):
        available, missing = self.check_file_components()
        prediction_ok = self.check_predictions()
        java_ok, mars_ok = self.check_runtime_environment()

        self.total_label.setText(str(len(self.component_widgets)))
        self.ready_label.setText(str(available))
        self.missing_label.setText(str(missing))
        self.check_label.setText(datetime.now().strftime("%H:%M:%S"))

        integration_ready = (
            prediction_ok and java_ok and mars_ok
            and (self.base_dir / "processor" / "traffic_risk.asm").exists()
            and (self.base_dir / "ai_engine" / "assembly_bridge.py").exists()
        )

        self.update_overall_status(missing, integration_ready)