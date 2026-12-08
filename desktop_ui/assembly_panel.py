from pathlib import Path
import sys

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame,
    QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox
)
from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QColor

BASE_DIR = Path(__file__).resolve().parent.parent

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from ai_engine.assembly_bridge import AssemblyBridge


BG = "#07111f"
PANEL = "#0d1b2c"
BORDER = "#1b344d"
CYAN = "#32c5f4"
GREEN = "#25d69a"
RED = "#ff5d70"
ORANGE = "#f6ad45"
PURPLE = "#a78bfa"
TEXT = "#e8f3fc"
MUTED = "#7891aa"

CLASSIFICATION_COLORS = {
    "DUSUK": GREEN,
    "ORTA": CYAN,
    "YUKSEK": ORANGE,
    "KRITIK": RED,
}


class AssemblyWorker(QThread):

    finished_signal = Signal(dict)

    def run(self):
        try:
            bridge = AssemblyBridge()
            result = bridge.run_all_predictions()
            self.finished_signal.emit(result)

        except Exception as error:
            self.finished_signal.emit({
                "success": False,
                "message": str(error),
                "results": []
            })


class AssemblyPanel(QWidget):

    def __init__(self):
        super().__init__()

        self.worker = None
        self.last_results = []

        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: Segoe UI;
            }}
        """)

        self.main_layout = QVBoxLayout(self)
        self.main_layout.setContentsMargins(25, 22, 25, 22)
        self.main_layout.setSpacing(16)

        # HEADER
        header = QHBoxLayout()

        title_area = QVBoxLayout()

        title = QLabel("MIPS ASSEMBLY CENTER")
        title.setStyleSheet("""
            font-size: 25px;
            font-weight: bold;
            color: #e8f3fc;
        """)

        subtitle = QLabel(
            "Python AI prediction / MIPS execution / register analysis"
        )

        subtitle.setStyleSheet(
            f"color: {MUTED}; font-size: 11px;"
        )

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.run_button = QPushButton(
            "▶  RUN ASSEMBLY ANALYSIS"
        )

        self.run_button.setCursor(
            Qt.CursorShape.PointingHandCursor
        )

        self.run_button.setStyleSheet(f"""
            QPushButton {{
                background: #10334b;
                border: 1px solid {CYAN};
                color: {CYAN};
                padding: 12px 17px;
                border-radius: 8px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background: #164765;
            }}
            QPushButton:disabled {{
                color: {MUTED};
                border-color: {BORDER};
            }}
        """)

        self.run_button.clicked.connect(self.run_analysis)

        header.addWidget(self.run_button)
        self.main_layout.addLayout(header)

        # SUMMARY
        summary = QHBoxLayout()
        summary.setSpacing(12)

        self.total_value = QLabel("7")
        self.success_value = QLabel("--")
        self.average_value = QLabel("--")
        self.status_value = QLabel("WAITING")

        self.add_summary_card(
            summary, "ROADS ANALYZED",
            self.total_value, CYAN
        )

        self.add_summary_card(
            summary, "SUCCESSFUL",
            self.success_value, GREEN
        )

        self.add_summary_card(
            summary, "AVERAGE AI RISK",
            self.average_value, PURPLE
        )

        self.add_summary_card(
            summary, "PROCESSOR STATUS",
            self.status_value, ORANGE
        )

        self.main_layout.addLayout(summary)

        # TABLE HEADER
        section = QHBoxLayout()

        section_title = QLabel("ASSEMBLY CLASSIFICATION RESULTS")
        section_title.setStyleSheet("""
            font-size: 14px;
            font-weight: bold;
        """)

        section.addWidget(section_title)
        section.addStretch()

        self.status_label = QLabel("AWAITING EXECUTION")
        self.status_label.setStyleSheet(
            f"color: {ORANGE}; font-size: 10px; font-weight: bold;"
        )

        section.addWidget(self.status_label)
        self.main_layout.addLayout(section)

        # TABLE
        self.table = QTableWidget(0, 4)

        self.table.setHorizontalHeaderLabels([
            "ROAD",
            "PYTHON AI RISK",
            "MIPS INPUT",
            "ASSEMBLY CLASS"
        ])

        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.table.verticalHeader().setVisible(False)

        self.table.setEditTriggers(
            QTableWidget.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )

        self.table.setStyleSheet(f"""
            QTableWidget {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 10px;
                gridline-color: {BORDER};
                color: {TEXT};
                font-size: 12px;
            }}
            QHeaderView::section {{
                background: #10263b;
                color: {CYAN};
                border: none;
                padding: 12px;
                font-weight: bold;
            }}
            QTableWidget::item {{
                padding: 10px;
            }}
            QTableWidget::item:selected {{
                background: #164765;
            }}
        """)

        self.main_layout.addWidget(self.table)

        # REGISTER REPORT
        register_frame = QFrame()

        register_frame.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 10px;
            }}
        """)

        register_layout = QVBoxLayout(register_frame)
        register_layout.setContentsMargins(16, 14, 16, 14)

        register_title = QLabel("PROCESSOR REGISTER REPORT")
        register_title.setStyleSheet(
            f"color: {CYAN}; font-weight: bold; font-size: 12px;"
        )

        register_layout.addWidget(register_title)

        self.register_output = QLabel(
            "Assembly register information will appear here."
        )

        self.register_output.setWordWrap(True)

        self.register_output.setStyleSheet(
            f"color: {TEXT}; font-size: 11px;"
        )

        register_layout.addWidget(self.register_output)

        self.main_layout.addWidget(register_frame)

        # FOOTER
        self.message_label = QLabel(
            "Python AI → Assembly Bridge → MIPS Classification"
        )

        self.message_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.message_label.setStyleSheet(
            f"color: {MUTED}; font-size: 10px; padding: 8px;"
        )

        self.main_layout.addWidget(self.message_label)

        self.main_layout.addStretch()

    def add_summary_card(self, layout, name, value, accent):

        card = QFrame()

        card.setMinimumHeight(95)

        card.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 10px;
            }}
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(13, 12, 13, 12)

        label = QLabel(name)
        label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: bold;"
        )

        value.setStyleSheet(
            f"color: {accent}; font-size: 20px; font-weight: bold;"
        )

        card_layout.addWidget(label)
        card_layout.addWidget(value)

        layout.addWidget(card)

    def run_analysis(self):

        if self.worker is not None and self.worker.isRunning():
            return

        self.run_button.setEnabled(False)
        self.run_button.setText("PROCESSING...")

        self.status_label.setText("ASSEMBLY RUNNING")
        self.status_label.setStyleSheet(
            f"color: {ORANGE}; font-weight: bold;"
        )

        self.message_label.setText(
            "AI predictions are being transferred to MIPS Assembly..."
        )

        self.worker = AssemblyWorker()
        self.worker.finished_signal.connect(self.show_results)
        self.worker.start()

    def _append_result_row(self, item):
        row = self.table.rowCount()
        self.table.insertRow(row)

        values = [
            item["road"],
            f"{item['risk']:.2f}%",
            str(item["assembly_input"]),
            item["classification"]
        ]

        for col, value in enumerate(values):
            cell = QTableWidgetItem(value)
            cell.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            if col == 3:
                color = CLASSIFICATION_COLORS.get(value, TEXT)
                cell.setForeground(Qt.GlobalColor.white)
                cell.setBackground(QColor(color))

            self.table.setItem(row, col, cell)

    def _extract_register_report(self, item, current_report):
        output = item.get("output", "")
        if "--- REGISTER RAPORU ---" not in output:
            return current_report

        report = output.split("--- REGISTER RAPORU ---", 1)[1]
        return [f"{item['road']} REGISTER REPORT", report.strip()]

    def _update_summary_status(self, result, results, successful, risk_total):
        self.success_value.setText(str(successful))
        self.average_value.setText(
            f"{risk_total / successful:.2f}%"
            if successful else "--"
        )
        self.total_value.setText(str(len(results)))

        if result.get("success") and successful == 7:
            self.status_value.setText("OPERATIONAL")
            self.status_value.setStyleSheet(
                f"color: {GREEN}; font-size: 20px; font-weight: bold;"
            )
            self.status_label.setText("7/7 EXECUTIONS SUCCESSFUL")
            self.status_label.setStyleSheet(
                f"color: {GREEN}; font-weight: bold;"
            )
            self.message_label.setText(
                "Python AI predictions successfully classified by MIPS Assembly."
            )
        else:
            self.status_value.setText("WARNING")
            self.status_value.setStyleSheet(
                f"color: {ORANGE}; font-size: 18px; font-weight: bold;"
            )
            self.status_label.setText("EXECUTION INCOMPLETE")
            self.status_label.setStyleSheet(
                f"color: {ORANGE}; font-weight: bold;"
            )
            self.message_label.setText(
                result.get("message", "Assembly execution error.")
            )

    def show_results(self, result):

        self.run_button.setEnabled(True)
        self.run_button.setText("▶  RUN ASSEMBLY ANALYSIS")

        results = result.get("results", [])
        self.last_results = results
        self.table.setRowCount(0)

        successful = 0
        risk_total = 0
        register_text = []

        for item in results:
            if not item.get("success"):
                continue

            successful += 1
            risk_total += item["risk"]
            self._append_result_row(item)
            register_text = self._extract_register_report(item, register_text)

        self._update_summary_status(result, results, successful, risk_total)

        if register_text:
            self.register_output.setText("\n".join(register_text))
        else:
            self.register_output.setText("No register report available.")

        if not results:
            QMessageBox.warning(
                self,
                "Assembly Error",
                result.get("message", "Assembly execution failed.")
            )
