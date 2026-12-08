
import os

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTextEdit
)
from PySide6.QtCore import (
    Qt, QProcess, QTimer, QPointF, QRectF
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont
)

from event_logger import EventLogger


BG = "#07111f"
PANEL = "#0b1a2b"
PANEL2 = "#10243a"
BORDER = "#1b3852"
CYAN = "#38d5ff"
BLUE = "#168bd0"
TEXT = "#e8f3fc"
MUTED = "#7891aa"
GREEN = "#25d69a"
YELLOW = "#f6c453"
RED = "#ff5d70"
ORANGE = "#f6a545"
FONT_FAMILY = "Segoe UI"


class SimulationCanvas(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumHeight(300)
        self.phase = 0

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.start(60)

    def animate(self):
        self.phase = (self.phase + 2) % 360
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        width = self.width()
        height = self.height()

        painter.fillRect(
            self.rect(), QColor("#081827")
        )

        self.draw_background_grid(
            painter, width, height
        )

        painter.setPen(QPen(QColor(BORDER), 1))
        painter.drawRoundedRect(
            QRectF(10, 10, width - 20, height - 20),
            12, 12
        )

        self.draw_titles(painter)
        points = self.get_network_points(width, height)
        connections = [
            (0, 1), (0, 2), (1, 3),
            (2, 3), (1, 2), (3, 4), (2, 4)
        ]

        self.draw_connections(
            painter, points, connections
        )
        self.draw_vehicles(
            painter, points, connections
        )
        self.draw_intersections(painter, points)
        self.draw_footer(painter, height)

        painter.end()

    @staticmethod
    def draw_background_grid(painter, width, height):
        painter.setPen(QPen(QColor("#142a3e"), 1))

        for x in range(0, width, 25):
            painter.drawLine(x, 0, x, height)

        for y in range(0, height, 25):
            painter.drawLine(0, y, width, y)

    @staticmethod
    def draw_titles(painter):
        painter.setPen(QColor(CYAN))
        painter.setFont(
            QFont(FONT_FAMILY, 9, QFont.Weight.Bold)
        )
        painter.drawText(
            28, 38, "NETWORK SIMULATION PREVIEW"
        )

        painter.setPen(QColor(MUTED))
        painter.setFont(QFont(FONT_FAMILY, 8))
        painter.drawText(
            28, 56, "ILLUSTRATIVE ROAD TOPOLOGY"
        )

    @staticmethod
    def get_network_points(width, height):
        return [
            QPointF(width * .12, height * .55),
            QPointF(width * .32, height * .30),
            QPointF(width * .32, height * .78),
            QPointF(width * .61, height * .30),
            QPointF(width * .85, height * .55)
        ]

    @staticmethod
    def draw_connections(painter, points, connections):
        for start, end in connections:
            point_a = points[start]
            point_b = points[end]

            painter.setPen(QPen(
                QColor("#243b51"),
                15,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap
            ))
            painter.drawLine(point_a, point_b)

            painter.setPen(QPen(
                QColor("#49627a"),
                1,
                Qt.PenStyle.DashLine
            ))
            painter.drawLine(point_a, point_b)

    def draw_vehicles(self, painter, points, connections):
        vehicle_colors = [
            QColor(CYAN),
            QColor(GREEN),
            QColor(ORANGE),
            QColor("#a78bfa")
        ]

        for index, (start, end) in enumerate(connections):
            point_a = points[start]
            point_b = points[end]

            phase = (
                self.phase / 360 + index * .17
            ) % 1

            x = point_a.x() + (
                point_b.x() - point_a.x()
            ) * phase

            y = point_a.y() + (
                point_b.y() - point_a.y()
            ) * phase

            color = vehicle_colors[
                index % len(vehicle_colors)
            ]

            self.draw_vehicle(
                painter, x, y, color
            )

    @staticmethod
    def draw_vehicle(painter, x, y, color):
        painter.setPen(Qt.PenStyle.NoPen)

        painter.setBrush(QColor(
            color.red(),
            color.green(),
            color.blue(),
            45
        ))

        painter.drawEllipse(
            QPointF(x, y), 11, 11
        )

        painter.setBrush(color)
        painter.drawRoundedRect(
            QRectF(x - 4, y - 3, 8, 6),
            2, 2
        )

    @staticmethod
    def draw_intersections(painter, points):
        for index, point in enumerate(points):
            painter.setPen(QPen(QColor(CYAN), 2))
            painter.setBrush(QColor("#102b40"))
            painter.drawEllipse(point, 13, 13)

            painter.setPen(QColor(TEXT))
            painter.setFont(
                QFont(FONT_FAMILY, 9, QFont.Weight.Bold)
            )

            painter.drawText(
                QRectF(
                    point.x() - 10,
                    point.y() - 10,
                    20, 20
                ),
                Qt.AlignmentFlag.AlignCenter,
                chr(65 + index)
            )

    @staticmethod
    def draw_footer(painter, height):
        painter.setPen(QColor(MUTED))
        painter.setFont(QFont(FONT_FAMILY, 8))
        painter.drawText(
            28,
            height - 24,
            "VISUAL PREVIEW  |  ENGINE OUTPUT IS SHOWN IN EXECUTION LOG"
        )


class SimulationView(QWidget):

    def __init__(self):
        super().__init__()

        self.base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )

        self.simulation_path = os.path.join(
            self.base_dir,
            "ai_engine",
            "traffic_scenario.py"
        )

        self.output_buffer = ""
        self.error_buffer = ""
        self.user_stopped = False

        self.event_logger = EventLogger()

        self.process = QProcess(self)
        self.process.setWorkingDirectory(self.base_dir)

        self.process.readyReadStandardOutput.connect(
            self.read_stdout
        )
        self.process.readyReadStandardError.connect(
            self.read_stderr
        )
        self.process.finished.connect(
            self.process_finished
        )
        self.process.errorOccurred.connect(
            self.process_error
        )

        self.build_ui()

    # --------------------------------------------------
    # UI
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
                background: #087eae;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 11px 15px;
                font-weight: bold;
                font-size: 10px;
            }}

            QPushButton:hover {{
                background: #0c9bd1;
            }}

            QPushButton:disabled {{
                background: #263b53;
                color: #8195ad;
            }}

            QTextEdit {{
                background: #071321;
                color: #c7d9e9;
                border: 1px solid {BORDER};
                border-radius: 8px;
                padding: 10px;
                font-family: Consolas;
                font-size: 9px;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(25, 20, 25, 20)
        root.setSpacing(14)

        self.build_header(root)
        self.build_kpis(root)
        self.build_main_content(root)
        self.build_footer(root)

    def build_header(self, root):
        header = QHBoxLayout()

        title_area = QVBoxLayout()
        title_area.setSpacing(4)

        eyebrow = QLabel(
            "INTELLIGENCE / SCENARIO ENGINE"
        )
        eyebrow.setStyleSheet(
            f"color:{CYAN};font-size:9px;font-weight:bold;"
            "letter-spacing:2px;"
        )

        title = QLabel("Traffic Simulation Center")
        title.setStyleSheet(
            f"font-size:25px;font-weight:bold;color:{TEXT};"
        )

        subtitle = QLabel(
            "Scenario execution, network behavior and traffic analysis"
        )
        subtitle.setStyleSheet(
            f"font-size:10px;color:{MUTED};"
        )

        title_area.addWidget(eyebrow)
        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.status_label = QLabel("● SYSTEM READY")
        self.status_label.setStyleSheet(
            f"color:{GREEN};font-size:10px;font-weight:bold;"
        )
        header.addWidget(self.status_label)

        root.addLayout(header)

    def build_kpis(self, root):
        kpis = QHBoxLayout()
        kpis.setSpacing(12)

        self.state_value = self.create_metric(
            kpis, "EXECUTION STATUS", "READY", CYAN
        )

        self.engine_value = self.create_metric(
            kpis, "ACTIVE ENGINE", "PYTHON", BLUE
        )

        self.scenario_value = self.create_metric(
            kpis, "SCENARIO MODULE", "TRAFFIC", GREEN
        )

        self.output_value = self.create_metric(
            kpis, "OUTPUT STREAM", "WAITING", YELLOW
        )

        root.addLayout(kpis)

    def build_main_content(self, root):
        content = QHBoxLayout()
        content.setSpacing(14)

        left = QVBoxLayout()
        left.setSpacing(14)

        self.build_visual_panel(left)
        self.build_control_panel(left)

        content.addLayout(left, 6)

        right = QVBoxLayout()
        right.setSpacing(14)

        self.build_engine_panel(right)
        self.build_terminal_panel(right)

        content.addLayout(right, 4)

        root.addLayout(content, 1)

    def build_visual_panel(self, layout):
        visual_panel = QFrame()
        visual_panel.setObjectName("panel")

        visual_layout = QVBoxLayout(visual_panel)
        visual_layout.setContentsMargins(14, 14, 14, 14)
        visual_layout.setSpacing(10)

        visual_header = QHBoxLayout()

        visual_title = QLabel(
            "TRAFFIC NETWORK VISUALIZATION"
        )
        visual_title.setStyleSheet(
            f"font-size:11px;font-weight:bold;color:{TEXT};"
        )

        preview_tag = QLabel("PREVIEW")
        preview_tag.setStyleSheet(
            f"color:{CYAN};font-size:8px;font-weight:bold;"
        )

        visual_header.addWidget(visual_title)
        visual_header.addStretch()
        visual_header.addWidget(preview_tag)

        visual_layout.addLayout(visual_header)

        self.canvas = SimulationCanvas()
        visual_layout.addWidget(self.canvas, 1)

        layout.addWidget(visual_panel, 3)

    def build_control_panel(self, layout):
        control_panel = QFrame()
        control_panel.setObjectName("panel")

        control_layout = QHBoxLayout(control_panel)
        control_layout.setContentsMargins(16, 13, 16, 13)

        control_text = QVBoxLayout()
        control_text.setSpacing(4)

        control_title = QLabel("SIMULATION CONTROL")
        control_title.setStyleSheet(
            f"font-size:12px;font-weight:bold;color:{TEXT};"
        )

        control_desc = QLabel(
            "Run the Python scenario engine and inspect its output."
        )
        control_desc.setStyleSheet(
            f"font-size:9px;color:{MUTED};"
        )
        control_desc.setWordWrap(True)

        control_text.addWidget(control_title)
        control_text.addWidget(control_desc)

        control_layout.addLayout(control_text)
        control_layout.addStretch()

        self.start_button = QPushButton(
            "▶  START ENGINE"
        )
        self.start_button.clicked.connect(
            self.start_simulation
        )

        self.stop_button = QPushButton("■  STOP")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(
            self.stop_simulation
        )

        control_layout.addWidget(self.start_button)
        control_layout.addWidget(self.stop_button)

        layout.addWidget(control_panel)

    def build_engine_panel(self, layout):
        engine_panel = QFrame()
        engine_panel.setObjectName("panel")

        engine_layout = QVBoxLayout(engine_panel)
        engine_layout.setContentsMargins(16, 16, 16, 16)
        engine_layout.setSpacing(11)

        engine_title = QLabel("ENGINE STATUS")
        engine_title.setStyleSheet(
            f"font-size:11px;font-weight:bold;color:{TEXT};"
        )

        engine_layout.addWidget(engine_title)

        self.engine_status = QLabel("READY FOR EXECUTION")
        self.engine_status.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{GREEN};"
        )

        engine_layout.addWidget(self.engine_status)

        self.execution_info = QLabel(
            "Python scenario process is currently idle."
        )
        self.execution_info.setWordWrap(True)
        self.execution_info.setStyleSheet(
            f"font-size:9px;color:{MUTED};"
        )

        engine_layout.addWidget(self.execution_info)
        engine_layout.addSpacing(8)

        self.file_status = QLabel(
            "● SCENARIO FILE CHECK"
        )
        self.file_status.setStyleSheet(
            f"font-size:9px;color:{MUTED};"
        )
        engine_layout.addWidget(self.file_status)

        self.process_status = QLabel(
            "● PROCESS NOT STARTED"
        )
        self.process_status.setStyleSheet(
            f"font-size:9px;color:{MUTED};"
        )
        engine_layout.addWidget(self.process_status)

        layout.addWidget(engine_panel)

    def build_terminal_panel(self, layout):
        log_panel = QFrame()
        log_panel.setObjectName("panel")

        log_layout = QVBoxLayout(log_panel)
        log_layout.setContentsMargins(13, 13, 13, 13)
        log_layout.setSpacing(9)

        log_header = QHBoxLayout()

        log_title = QLabel("EXECUTION TERMINAL")
        log_title.setStyleSheet(
            f"font-size:11px;font-weight:bold;color:{TEXT};"
        )

        self.log_status = QLabel("IDLE")
        self.log_status.setStyleSheet(
            f"font-size:8px;color:{MUTED};font-weight:bold;"
        )

        log_header.addWidget(log_title)
        log_header.addStretch()
        log_header.addWidget(self.log_status)

        log_layout.addLayout(log_header)

        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setPlaceholderText(
            "Engine output will appear here..."
        )
        self.output.setMinimumHeight(220)

        log_layout.addWidget(self.output, 1)

        self.clear_button = QPushButton("CLEAR TERMINAL")
        self.clear_button.clicked.connect(
            self.clear_output
        )
        log_layout.addWidget(self.clear_button)

        layout.addWidget(log_panel, 1)

    @staticmethod
    def build_footer(root):
        footer = QHBoxLayout()

        footer_left = QLabel(
            "SMARTFLOW AI  /  TRAFFIC SIMULATION"
        )
        footer_left.setStyleSheet(
            "color:#526b83;font-size:8px;font-weight:bold;"
        )

        footer_right = QLabel(
            "PYTHON SCENARIO ENGINE  •  LOCAL EXECUTION"
        )
        footer_right.setStyleSheet(
            "color:#526b83;font-size:8px;"
        )

        footer.addWidget(footer_left)
        footer.addStretch()
        footer.addWidget(footer_right)

        root.addLayout(footer)

    @staticmethod
    def create_metric(layout, heading, value, color):
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setMinimumHeight(76)

        box = QVBoxLayout(panel)
        box.setContentsMargins(14, 10, 14, 10)
        box.setSpacing(5)

        label = QLabel(heading)
        label.setStyleSheet(
            f"font-size:8px;color:{MUTED};font-weight:bold;"
        )

        value_label = QLabel(value)
        value_label.setStyleSheet(
            f"font-size:15px;color:{color};font-weight:bold;"
        )

        box.addWidget(label)
        box.addWidget(value_label)

        layout.addWidget(panel, 1)
        return value_label

    # --------------------------------------------------
    # PROCESS CONTROL
    # --------------------------------------------------

    def start_simulation(self):
        if (
            self.process.state()
            != QProcess.ProcessState.NotRunning
        ):
            return

        if not os.path.exists(self.simulation_path):
            self.output.setPlainText(
                "ERROR: traffic_scenario.py not found.\n"
                + self.simulation_path
            )
            self.finish_error("Simulation file not found.")
            return

        self.output_buffer = ""
        self.error_buffer = ""
        self.user_stopped = False

        self.output.clear()
        self.output.append(
            "SMARTFLOW AI SCENARIO ENGINE\n"
            "------------------------------------\n"
            "Initializing Python process...\n"
        )

        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)

        self.state_value.setText("RUNNING")
        self.output_value.setText("STREAMING")
        self.set_status("RUNNING", YELLOW)

        self.engine_status.setText("ENGINE RUNNING")
        self.engine_status.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{YELLOW};"
        )

        self.execution_info.setText(
            "Scenario process is executing. "
            "Results are being received from Python."
        )

        self.file_status.setText("● SCENARIO FILE FOUND")
        self.file_status.setStyleSheet(
            f"font-size:9px;color:{GREEN};"
        )

        self.process_status.setText("● PROCESS STARTING")
        self.process_status.setStyleSheet(
            f"font-size:9px;color:{YELLOW};"
        )

        self.log_status.setText("RUNNING")

        try:
            self.event_logger.log(
                "Traffic simulation started"
            )
        except Exception:
            pass

        self.process.setProgram("py")
        self.process.setArguments([
            "-u", self.simulation_path
        ])
        self.process.start()

    def read_stdout(self):
        data = bytes(
            self.process.readAllStandardOutput()
        ).decode("utf-8", errors="replace")

        if data:
            self.output_buffer += data
            self.update_output()

    def read_stderr(self):
        data = bytes(
            self.process.readAllStandardError()
        ).decode("utf-8", errors="replace")

        if data:
            self.error_buffer += data
            self.update_output()

    def update_output(self):
        full_text = self.output_buffer

        if self.error_buffer:
            full_text += (
                "\n\n[ERROR OUTPUT]\n"
                + self.error_buffer
            )

        self.output.setPlainText(full_text)

        cursor = self.output.textCursor()
        cursor.movePosition(
            cursor.MoveOperation.End
        )
        self.output.setTextCursor(cursor)

    def process_finished(self, exit_code, exit_status):
        self.read_stdout()
        self.read_stderr()

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        if self.user_stopped:
            message = self.handle_user_stopped()

        elif exit_code == 0:
            message = self.handle_successful_execution()

        else:
            message = self.handle_failed_execution(exit_code)

        try:
            self.event_logger.log(message)
        except Exception:
            pass

    def handle_user_stopped(self):
        self.state_value.setText("STOPPED")
        self.output_value.setText("STOPPED")
        self.set_status("STOPPED", YELLOW)

        self.engine_status.setText("STOPPED BY USER")
        self.engine_status.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{YELLOW};"
        )

        self.execution_info.setText(
            "The simulation was stopped manually."
        )
        self.log_status.setText("STOPPED")

        return "Traffic simulation stopped by user"

    def handle_successful_execution(self):
        self.state_value.setText("COMPLETED")
        self.output_value.setText("COMPLETE")
        self.set_status("COMPLETED", GREEN)

        self.engine_status.setText("EXECUTION SUCCESSFUL")
        self.engine_status.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{GREEN};"
        )

        self.execution_info.setText(
            "The scenario engine completed successfully."
        )
        self.process_status.setText("● PROCESS COMPLETED")
        self.process_status.setStyleSheet(
            f"font-size:9px;color:{GREEN};"
        )
        self.log_status.setText("SUCCESS")

        return "Traffic simulation completed"

    def handle_failed_execution(self, exit_code):
        self.state_value.setText("FAILED")
        self.output_value.setText("ERROR")
        self.set_status("ENGINE ERROR", RED)

        self.engine_status.setText("EXECUTION FAILED")
        self.engine_status.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{RED};"
        )

        self.execution_info.setText(
            f"Process exited with code {exit_code}."
        )
        self.process_status.setText("● PROCESS FAILED")
        self.process_status.setStyleSheet(
            f"font-size:9px;color:{RED};"
        )
        self.log_status.setText("FAILED")

        return "Traffic simulation failed"

    def process_error(self, error):
        if error == QProcess.ProcessError.FailedToStart:
            self.finish_error(
                "Python process could not be started. "
                "Check Python installation and the py command."
            )

    def stop_simulation(self):
        if (
            self.process.state()
            == QProcess.ProcessState.NotRunning
        ):
            return

        self.user_stopped = True
        self.output.append(
            "\n\nStop requested. Terminating process..."
        )

        self.process.terminate()

        QTimer.singleShot(
            2000, self.force_stop_if_running
        )

    def force_stop_if_running(self):
        if (
            self.user_stopped
            and self.process.state()
            != QProcess.ProcessState.NotRunning
        ):
            self.process.kill()

    def finish_error(self, message):
        self.output.append("\n\nERROR: " + message)

        self.state_value.setText("FAILED")
        self.output_value.setText("ERROR")
        self.set_status("ENGINE ERROR", RED)

        self.engine_status.setText("PROCESS FAILED")
        self.engine_status.setStyleSheet(
            f"font-size:13px;font-weight:bold;color:{RED};"
        )

        self.execution_info.setText(message)
        self.log_status.setText("ERROR")

        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)

        try:
            self.event_logger.log(
                "Traffic simulation failed",
                message
            )
        except Exception:
            pass

    def clear_output(self):
        if (
            self.process.state()
            == QProcess.ProcessState.NotRunning
        ):
            self.output.clear()
            self.output_buffer = ""
            self.error_buffer = ""
            self.output_value.setText("WAITING")

    def set_status(self, text, color):
        self.status_label.setText(f"● {text}")
        self.status_label.setStyleSheet(
            f"color:{color};font-size:10px;font-weight:bold;"
        )
