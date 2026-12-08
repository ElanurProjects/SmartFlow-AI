
import os
import re
import sys
import time

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame,
    QTextEdit, QComboBox, QGridLayout,
    QScrollArea
)
from PySide6.QtCore import Qt, Signal, QProcess, QTimer


BG = "#081321"
PANEL = "#101f33"
BORDER = "#203b56"
CYAN = "#28c8ff"
TEXT = "#e8f4ff"
MUTED = "#829bb5"
GREEN = "#25d99a"
YELLOW = "#ffc857"
RED = "#ff647c"


class RoutePanel(QWidget):

    route_calculated = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

        self.engine_path = os.path.join(
            self.base_dir, "ai_engine", "main.py"
        )

        self.scenario_path = os.path.join(
            self.base_dir, "data", "traffic_scenario.txt"
        )

        self.prediction_path = os.path.join(
            self.base_dir, "data", "ai_prediction.txt"
        )

        self.process = QProcess(self)
        self.process.setWorkingDirectory(self.base_dir)

        self.process.readyReadStandardOutput.connect(self.read_stdout)
        self.process.readyReadStandardError.connect(self.read_stderr)
        self.process.finished.connect(self.process_finished)
        self.process.errorOccurred.connect(self.process_error)

        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.handle_timeout)

        self.live_monitor_timer = QTimer(self)
        self.live_monitor_timer.setInterval(1500)
        self.live_monitor_timer.timeout.connect(self.check_live_risks)

        self.auto_route_enabled = True
        self.last_risk_snapshot = {}
        self.last_auto_run = 0.0
        self.auto_cooldown = 8.0
        self.risk_change_threshold = 8.0

        self.active_start = "A"
        self.active_target = "E"

        self.output_buffer = ""
        self.error_buffer = ""
        self.current_scenario = "NORMAL"

        self.last_route = []
        self.last_cost = None

        self.build_ui()

    # ==================================================
    # USER INTERFACE
    # ==================================================

    def build_ui(self):

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {BG};
                color: {TEXT};
                font-family: Segoe UI;
            }}

            QFrame#panel {{
                background-color: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 12px;
            }}

            QLabel {{
                color: {TEXT};
            }}

            QComboBox {{
                background-color: #0b1b2e;
                border: 1px solid {BORDER};
                border-radius: 7px;
                padding: 9px;
                color: {TEXT};
                min-width: 100px;
            }}

            QComboBox QAbstractItemView {{
                background-color: {PANEL};
                color: {TEXT};
                selection-background-color: #17476b;
            }}

            QTextEdit {{
                background-color: #07111e;
                border: 1px solid {BORDER};
                border-radius: 8px;
                color: #b8d8ef;
                padding: 10px;
                font-family: Consolas;
                font-size: 10pt;
            }}

            QPushButton {{
                background-color: #142c43;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                border: 1px solid {CYAN};
                background-color: #193b59;
            }}

            QPushButton:disabled {{
                color: #60758a;
                background-color: #101c2b;
            }}

            QScrollArea {{
                background-color: transparent;
                border: none;
            }}

            QScrollBar:vertical {{
                background: #0b1929;
                width: 11px;
                margin: 2px;
                border-radius: 5px;
            }}

            QScrollBar::handle:vertical {{
                background: #245477;
                min-height: 35px;
                border-radius: 5px;
            }}

            QScrollBar::handle:vertical:hover {{
                background: {CYAN};
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0px;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(10)

        header = QVBoxLayout()

        title = QLabel("INTELLIGENT ROUTE OPTIMIZATION")
        title.setStyleSheet(
            f"font-size: 20px; font-weight: bold; color: {CYAN};"
        )

        subtitle = QLabel(
            "AI-powered traffic analysis and dynamic route planning"
        )
        subtitle.setStyleSheet(
            f"font-size: 10pt; color: {MUTED};"
        )

        header.addWidget(title)
        header.addWidget(subtitle)
        root.addLayout(header)

        self.status_label = QLabel("● SYSTEM READY")
        self.status_label.setStyleSheet(
            f"color: {GREEN}; font-weight: bold; padding: 5px;"
        )
        root.addWidget(self.status_label)

        # ROUTE SELECTION

        selection_frame = QFrame()
        selection_frame.setObjectName("panel")

        selection_layout = QVBoxLayout(selection_frame)
        selection_layout.setContentsMargins(14, 12, 14, 12)
        selection_layout.setSpacing(10)

        selection_title = QLabel("ROUTE SELECTION")
        selection_title.setStyleSheet(
            f"font-size: 13px; font-weight: bold; color: {CYAN};"
        )
        selection_layout.addWidget(selection_title)

        controls = QHBoxLayout()
        controls.setSpacing(10)

        self.start_combo = QComboBox()
        self.target_combo = QComboBox()

        self.start_combo.addItems(["A", "B", "C", "D", "E"])
        self.target_combo.addItems(["A", "B", "C", "D", "E"])
        self.target_combo.setCurrentText("E")

        start_label = QLabel("START")
        start_label.setStyleSheet(
            f"color: {MUTED}; font-weight: bold;"
        )

        destination_label = QLabel("DESTINATION")
        destination_label.setStyleSheet(
            f"color: {MUTED}; font-weight: bold;"
        )

        controls.addWidget(start_label)
        controls.addWidget(self.start_combo, 1)
        controls.addWidget(destination_label)
        controls.addWidget(self.target_combo, 1)

        self.calculate_button = QPushButton(
            "CALCULATE OPTIMAL ROUTE"
        )
        self.calculate_button.clicked.connect(self.calculate_route)

        self.auto_route_button = QPushButton("AUTO ROUTE: ON")
        self.set_auto_button_style(True)
        self.auto_route_button.clicked.connect(self.toggle_auto_route)

        selection_layout.addLayout(controls)
        selection_layout.addWidget(self.calculate_button)
        selection_layout.addWidget(self.auto_route_button)

        root.addWidget(selection_frame)

        # SCROLL AREA

        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        self.scroll_area.setVerticalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAsNeeded
        )

        self.scroll_content = QWidget()
        self.content_layout = QVBoxLayout(self.scroll_content)
        self.content_layout.setContentsMargins(0, 4, 6, 4)
        self.content_layout.setSpacing(14)

        self.scroll_area.setWidget(self.scroll_content)
        root.addWidget(self.scroll_area, 1)

        # SCENARIOS

        scenario_frame = QFrame()
        scenario_frame.setObjectName("panel")

        scenario_layout = QVBoxLayout(scenario_frame)

        scenario_title = QLabel("TRAFFIC SCENARIO SIMULATION")
        scenario_title.setStyleSheet(
            f"font-size: 13px; font-weight: bold; color: {CYAN};"
        )
        scenario_layout.addWidget(scenario_title)

        scenario_buttons = QHBoxLayout()

        self.normal_button = QPushButton("NORMAL FLOW")
        self.peak_button = QPushButton("MORNING PEAK")
        self.rain_button = QPushButton("RAIN / ACCIDENT")

        self.normal_button.clicked.connect(
            lambda: self.run_scenario("NORMAL")
        )
        self.peak_button.clicked.connect(
            lambda: self.run_scenario("MORNING_PEAK")
        )
        self.rain_button.clicked.connect(
            lambda: self.run_scenario("RAIN_ACCIDENT")
        )

        scenario_buttons.addWidget(self.normal_button)
        scenario_buttons.addWidget(self.peak_button)
        scenario_buttons.addWidget(self.rain_button)

        scenario_layout.addLayout(scenario_buttons)

        self.scenario_info = QLabel("Active scenario: NORMAL FLOW")
        self.scenario_info.setStyleSheet(
            f"color: {GREEN}; padding-top: 5px;"
        )
        scenario_layout.addWidget(self.scenario_info)

        self.content_layout.addWidget(scenario_frame)

        # KPI CARDS

        cards = QGridLayout()
        cards.setSpacing(10)

        self.route_card, self.route_value = self.create_card(
            "OPTIMIZED ROUTE", "Waiting..."
        )

        self.cost_card, self.cost_value = self.create_card(
            "TOTAL ROUTE COST", "--"
        )

        self.scenario_card, self.scenario_value = self.create_card(
            "ACTIVE SCENARIO", "NORMAL"
        )

        cards.addWidget(self.route_card, 0, 0)
        cards.addWidget(self.cost_card, 0, 1)
        cards.addWidget(self.scenario_card, 0, 2)

        self.content_layout.addLayout(cards)

        # ROUTE RESULT

        result_frame = QFrame()
        result_frame.setObjectName("panel")

        result_layout = QVBoxLayout(result_frame)

        result_title = QLabel("CALCULATED ROUTE")
        result_title.setStyleSheet(
            f"font-size: 13px; font-weight: bold; color: {CYAN};"
        )

        self.route_label = QLabel(
            "Waiting for route calculation..."
        )
        self.route_label.setWordWrap(True)
        self.route_label.setStyleSheet(
            f"font-size: 17px; font-weight: bold; "
            f"color: {GREEN}; padding: 10px;"
        )

        result_layout.addWidget(result_title)
        result_layout.addWidget(self.route_label)

        self.content_layout.addWidget(result_frame)

        # WHY THIS ROUTE

        why_frame = QFrame()
        why_frame.setObjectName("panel")

        why_layout = QVBoxLayout(why_frame)

        why_title = QLabel("WHY THIS ROUTE?")
        why_title.setStyleSheet(
            f"font-size: 13px; font-weight: bold; color: {CYAN};"
        )

        self.why_output = QTextEdit()
        self.why_output.setReadOnly(True)
        self.why_output.setMinimumHeight(180)
        self.why_output.setPlaceholderText(
            "Route decision analysis will appear here..."
        )

        why_layout.addWidget(why_title)
        why_layout.addWidget(self.why_output)

        self.content_layout.addWidget(why_frame)

        # EXECUTION LOG

        log_frame = QFrame()
        log_frame.setObjectName("panel")

        log_layout = QVBoxLayout(log_frame)

        log_title = QLabel("EXECUTION LOG")
        log_title.setStyleSheet(
            f"font-weight: bold; color: {CYAN};"
        )

        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        self.log_output.setMinimumHeight(160)

        log_layout.addWidget(log_title)
        log_layout.addWidget(self.log_output)

        self.content_layout.addWidget(log_frame)
        self.content_layout.addStretch()

    # ==================================================
    # UI HELPERS
    # ==================================================

    def create_card(self, title, value):

        frame = QFrame()
        frame.setObjectName("panel")

        layout = QVBoxLayout(frame)

        title_label = QLabel(title)
        title_label.setStyleSheet(
            f"font-size: 9pt; color: {MUTED};"
        )

        value_label = QLabel(value)
        value_label.setStyleSheet(
            f"font-size: 15px; font-weight: bold; color: {CYAN};"
        )
        value_label.setWordWrap(True)

        layout.addWidget(title_label)
        layout.addWidget(value_label)

        return frame, value_label

    def set_status(self, message, color=GREEN):

        self.status_label.setText("● " + message)
        self.status_label.setStyleSheet(
            f"color: {color}; font-weight: bold; padding: 5px;"
        )

    def set_auto_button_style(self, enabled):

        if enabled:
            self.auto_route_button.setText("AUTO ROUTE: ON")
            self.auto_route_button.setStyleSheet(
                f"background-color: #123b36; color: {GREEN}; "
                f"border: 1px solid {GREEN}; border-radius: 8px; "
                "padding: 10px 14px; font-weight: bold;"
            )
        else:
            self.auto_route_button.setText("AUTO ROUTE: OFF")
            self.auto_route_button.setStyleSheet(
                f"background-color: #3b202b; color: {RED}; "
                f"border: 1px solid {RED}; border-radius: 8px; "
                "padding: 10px 14px; font-weight: bold;"
            )

    # ==================================================
    # SCENARIO MANAGEMENT
    # ==================================================

    def set_scenario(self, scenario):

        self.current_scenario = scenario

        labels = {
            "NORMAL": "NORMAL FLOW",
            "MORNING_PEAK": "MORNING PEAK",
            "RAIN_ACCIDENT": "RAIN / ACCIDENT RISK"
        }

        self.scenario_info.setText(
            "Active scenario: " + labels[scenario]
        )

        self.scenario_value.setText(labels[scenario])

    def run_scenario(self, scenario):

        self.set_scenario(scenario)
        self.calculate_route()

    def write_scenario_file(self):

        os.makedirs(
            os.path.dirname(self.scenario_path),
            exist_ok=True
        )

        with open(
            self.scenario_path,
            "w",
            encoding="utf-8"
        ) as file:
            file.write(self.current_scenario + "\n")

    # ==================================================
    # LIVE AI RISK MONITORING
    # ==================================================

    def read_risk_snapshot(self):

        risks = {}

        if not os.path.exists(self.prediction_path):
            return risks

        try:
            with open(
                self.prediction_path,
                "r",
                encoding="utf-8"
            ) as file:
                content = file.read()

            matches = re.findall(
                r"(R[1-7])\s*[:;=,]\s*([\d]+(?:\.[\d]+)?)",
                content
            )

            for road, value in matches:
                risks[road] = float(value)

        except (OSError, ValueError):
            return {}

        return risks

    def toggle_auto_route(self):

        self.auto_route_enabled = not self.auto_route_enabled

        self.set_auto_button_style(self.auto_route_enabled)

        if self.auto_route_enabled:

            if self.last_route:
                self.last_risk_snapshot = self.read_risk_snapshot()
                self.live_monitor_timer.start()

            self.log_output.append(
                "[LIVE] Automatic route optimization enabled."
            )

        else:

            self.live_monitor_timer.stop()

            self.log_output.append(
                "[LIVE] Automatic route optimization disabled."
            )

    def check_live_risks(self):

        if not self.auto_route_enabled:
            return

        if not self.last_route:
            return

        if self.process.state() != QProcess.ProcessState.NotRunning:
            return

        current_risks = self.read_risk_snapshot()

        if not current_risks:
            return

        if not self.last_risk_snapshot:
            self.last_risk_snapshot = current_risks
            return

        changed_roads = []

        for road, current_value in current_risks.items():

            previous_value = self.last_risk_snapshot.get(road)

            if previous_value is None:
                continue

            difference = abs(current_value - previous_value)

            if difference >= self.risk_change_threshold:
                changed_roads.append(
                    (road, previous_value, current_value)
                )

        if not changed_roads:
            return

        now = time.monotonic()

        if now - self.last_auto_run < self.auto_cooldown:
            return

        self.last_auto_run = now

        self.log_output.append(
            "\n[LIVE AI] Significant traffic risk change detected."
        )

        for road, old_value, new_value in changed_roads:
            self.log_output.append(
                f"{road}: {old_value:.2f} -> {new_value:.2f}"
            )

        self.log_output.append(
            "[LIVE AI] Recalculating optimal route..."
        )

        self.calculate_route(auto_trigger=True)

    # ==================================================
    # ROUTE CALCULATION
    # ==================================================

    def calculate_route(self, auto_trigger=False):

        if self.process.state() != QProcess.ProcessState.NotRunning:
            return

        start = self.start_combo.currentText()
        target = self.target_combo.currentText()

        if start == target:
            self.set_status(
                "START AND DESTINATION MUST BE DIFFERENT",
                RED
            )
            return

        if not os.path.exists(self.engine_path):
            self.set_status("AI ENGINE NOT FOUND", RED)
            self.log_output.append(
                "ERROR: ai_engine/main.py bulunamadi."
            )
            return

        try:
            self.write_scenario_file()
        except OSError as error:
            self.set_status("SCENARIO FILE ERROR", RED)
            self.log_output.append(str(error))
            return

        self.active_start = start
        self.active_target = target

        self.output_buffer = ""
        self.error_buffer = ""

        self.calculate_button.setEnabled(False)
        self.normal_button.setEnabled(False)
        self.peak_button.setEnabled(False)
        self.rain_button.setEnabled(False)

        self.set_status(
            "LIVE ROUTE REOPTIMIZATION..." if auto_trigger
            else "AI ANALYSIS RUNNING...",
            YELLOW
        )

        # Otomatik hesaplamada önceki başarılı sonucu ekranda tut.
        if not auto_trigger:
            self.route_label.setText("Calculating...")
            self.route_value.setText("Processing...")
            self.cost_value.setText("--")
            self.why_output.clear()
        else:
            self.log_output.append(
                "[LIVE AI] Previous successful route remains visible "
                "until the new calculation is complete."
            )

        self.log_output.append(
            "\n========================================"
        )

        self.log_output.append(
            "SMARTFLOW AI - NEW ROUTE CALCULATION"
        )

        if auto_trigger:
            self.log_output.append(
                "Trigger: LIVE AI RISK CHANGE"
            )

        self.log_output.append(
            "Scenario: " + self.current_scenario
        )

        self.log_output.append(
            f"Route: {start} -> {target}"
        )

        arguments = [
            "-u",
            self.engine_path,
            "--route",
            start,
            target
        ]

        self.process.start(sys.executable, arguments)
        self.timer.start(90000)

    def read_stdout(self):

        data = bytes(
            self.process.readAllStandardOutput()
        ).decode("utf-8", errors="replace")

        self.output_buffer += data

        cursor = self.log_output.textCursor()
        cursor.movePosition(cursor.MoveOperation.End)
        self.log_output.setTextCursor(cursor)
        self.log_output.insertPlainText(data)

    def read_stderr(self):

        data = bytes(
            self.process.readAllStandardError()
        ).decode("utf-8", errors="replace")

        self.error_buffer += data
        self.log_output.append(data)

    # ==================================================
    # ROUTE DECISION ANALYSIS
    # ==================================================

    def analyze_route(self, route, cost):

        risk_values = {}

        for road_id, risk_text in re.findall(
            r"(R[1-7])\s*[:;=,]\s*([\d.]+)",
            self.output_buffer
        ):
            risk_values[road_id] = float(risk_text)

        road_mapping = {
            frozenset(("A", "B")): "R1",
            frozenset(("A", "C")): "R2",
            frozenset(("B", "D")): "R3",
            frozenset(("C", "D")): "R4",
            frozenset(("B", "C")): "R5",
            frozenset(("D", "E")): "R6",
            frozenset(("C", "E")): "R7"
        }

        selected_roads = [
            road_mapping[frozenset((route[i], route[i + 1]))]
            for i in range(len(route) - 1)
            if frozenset((route[i], route[i + 1])) in road_mapping
        ]

        lines = [
            "ROUTE DECISION ANALYSIS",
            "------------------------------",
            "Selected route: " + " -> ".join(route),
            "Traffic scenario: " + self.current_scenario
        ]

        if cost is not None:
            lines.append(
                f"Total calculated cost: {cost:.2f}"
            )

        lines.extend(["", "SELECTED ROAD SEGMENTS"])

        for road in selected_roads:
            if road in risk_values:
                lines.append(
                    f"{road} | AI risk: {risk_values[road]:.2f}/100"
                )
            else:
                lines.append(road)

        lines.extend(["", "OTHER ROAD SEGMENTS"])

        all_roads = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]

        other_roads = [
            road for road in all_roads
            if road not in selected_roads
        ]

        for road in other_roads:
            if road in risk_values:
                lines.append(
                    f"{road} | AI risk: {risk_values[road]:.2f}/100"
                )
            else:
                lines.append(
                    f"{road} | Risk data unavailable"
                )

        lines.extend([
            "",
            "DECISION METHOD",
            "Edge cost = Distance + (AI risk x 0.5)",
            "Dijkstra selects the route with the lowest "
            "combined distance and risk cost."
        ])

        self.why_output.setPlainText("\n".join(lines))

    # ==================================================
    # ROUTE PERFORMANCE COMPARISON
    # ==================================================

    def add_route_comparison(
        self,
        previous_route,
        previous_cost,
        new_route,
        new_cost
    ):

        if previous_cost is None or new_cost is None:
            self.log_output.append(
                "[COMPARISON] Cost information unavailable."
            )
            return

        difference = previous_cost - new_cost

        lines = [
            "",
            "================================",
            "ROUTE PERFORMANCE COMPARISON",
            "================================",
            "Previous route: " + " -> ".join(previous_route),
            f"Previous optimization cost: {previous_cost:.2f}",
            "",
            "New route: " + " -> ".join(new_route),
            f"New optimization cost: {new_cost:.2f}",
            ""
        ]

        if previous_cost > 0:
            percentage = abs(difference) / previous_cost * 100
        else:
            percentage = 0.0

        if difference > 0:
            lines.extend([
                "RESULT: IMPROVEMENT",
                f"Cost reduced by {difference:.2f}",
                f"Improvement: {percentage:.2f}%"
            ])

            self.log_output.append(
                f"[COMPARISON] New route is better. "
                f"Cost reduced by {difference:.2f}."
            )

        elif difference < 0:
            lines.extend([
                "RESULT: COST INCREASED",
                f"Cost increased by {abs(difference):.2f}",
                f"Change: {percentage:.2f}%"
            ])

            self.log_output.append(
                f"[COMPARISON] New route cost increased by "
                f"{abs(difference):.2f}."
            )

        else:
            lines.extend([
                "RESULT: SAME OPTIMIZATION COST",
                "No cost difference detected."
            ])

            self.log_output.append(
                "[COMPARISON] Optimization cost remained unchanged."
            )

        current_text = self.why_output.toPlainText()

        self.why_output.setPlainText(
            current_text + "\n" + "\n".join(lines)
        )

    # ==================================================
    # PROCESS COMPLETION
    # ==================================================

    def process_finished(self, exit_code, exit_status):

        self.timer.stop()
        self.reset_button()

        if exit_code != 0:
            self.set_status("ROUTE CALCULATION FAILED", RED)

            self.log_output.append(
                "\nERROR: Engine returned exit code "
                + str(exit_code)
            )
            return

        route_match = re.search(
            r"En uygun rota:\s*([A-E](?:\s*->\s*[A-E])+)",
            self.output_buffer
        )

        cost_match = re.search(
            r"Toplam rota maliyeti:\s*([\d.,]+)",
            self.output_buffer
        )

        if not route_match:
            self.set_status("ROUTE RESULT NOT FOUND", RED)

            self.log_output.append(
                "Route output could not be parsed."
            )
            return

        route = [
            node.strip()
            for node in route_match.group(1).split("->")
        ]

        previous_route = self.last_route.copy()
        previous_cost = self.last_cost

        cost = None

        if cost_match:
            cost = float(
                cost_match.group(1).replace(",", ".")
            )

        # Yeni başarılı rotayı ekrana yaz.
        self.last_route = route

        self.route_label.setText(" → ".join(route))
        self.route_value.setText(" → ".join(route))

        if cost is not None:
            self.cost_value.setText(f"{cost:.2f}")

        self.route_calculated.emit(route)

        self.analyze_route(route, cost)

        # Önceki ve yeni rota karşılaştırması.
        if previous_route:
            self.add_route_comparison(
                previous_route,
                previous_cost,
                route,
                cost
            )
        else:
            self.log_output.append(
                "[COMPARISON] First successful route recorded. "
                "Future calculations will be compared with this result."
            )

        # Maliyet varsa sonraki karşılaştırma için sakla.
        if cost is not None:
            self.last_cost = cost

        self.set_status(
            "ROUTE SUCCESSFULLY CALCULATED",
            GREEN
        )

        self.log_output.append(
            "\nRoute calculation completed."
        )

        if previous_route and previous_route != route:
            self.log_output.append(
                "[LIVE AI] ROUTE CHANGED: "
                + " -> ".join(previous_route)
                + "  =>  "
                + " -> ".join(route)
            )

        self.last_risk_snapshot = self.read_risk_snapshot()

        if self.auto_route_enabled:
            self.live_monitor_timer.start()

    # ==================================================
    # PROCESS ERRORS AND TIMEOUT
    # ==================================================

    def process_error(self, error):

        self.timer.stop()
        self.reset_button()

        self.set_status("PROCESS ERROR", RED)

        self.log_output.append(
            "\nProcess error: " + str(error)
        )

    def handle_timeout(self):

        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill()

        self.reset_button()
        self.set_status("EXECUTION TIMEOUT", RED)

        self.log_output.append(
            "\nERROR: AI engine exceeded 90 seconds."
        )

    def reset_button(self):

        self.calculate_button.setEnabled(True)
        self.normal_button.setEnabled(True)
        self.peak_button.setEnabled(True)
        self.rain_button.setEnabled(True)

    def closeEvent(self, event):

        self.timer.stop()
        self.live_monitor_timer.stop()

        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.terminate()

            if not self.process.waitForFinished(2000):
                self.process.kill()
                self.process.waitForFinished(1000)

        event.accept()






