import os
import sys
import csv

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont,
    QLinearGradient
)

from simulation_view import SimulationView

BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from architecture_view import ArchitectureView
except ImportError:
    ArchitectureView = None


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
ORANGE = "#f6a545"
RED = "#ff5d70"
PURPLE = "#a78bfa"
FONT_FAMILY = "Segoe UI"
GRADIENT_BOOSTING = "Gradient Boosting"


# ======================================================
# SHARED COMPONENTS
# ======================================================

class MetricCard(QFrame):

    def __init__(self, heading, value, detail, color=CYAN):
        super().__init__()

        self.setObjectName("metricCard")
        self.setMinimumHeight(105)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 13, 16, 13)
        layout.setSpacing(7)

        title = QLabel(heading)
        title.setStyleSheet(
            f"color:{MUTED};font-size:8px;font-weight:bold;"
        )

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(
            f"color:{color};font-size:23px;font-weight:bold;"
        )

        description = QLabel(detail)
        description.setStyleSheet(
            f"color:{MUTED};font-size:8px;"
        )

        layout.addWidget(title)
        layout.addWidget(self.value_label)
        layout.addWidget(description)

        self.setStyleSheet(f"""
            QFrame#metricCard {{
                background:{PANEL};
                border:1px solid {BORDER};
                border-radius:11px;
            }}
        """)


class SectionPanel(QFrame):

    def __init__(self, title, subtitle=""):
        super().__init__()

        self.setObjectName("sectionPanel")

        self.setStyleSheet(f"""
            QFrame#sectionPanel {{
                background:{PANEL};
                border:1px solid {BORDER};
                border-radius:12px;
            }}
        """)

        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(16, 15, 16, 15)
        self.layout_box.setSpacing(10)

        header = QVBoxLayout()
        header.setSpacing(4)

        heading = QLabel(title)
        heading.setStyleSheet(
            f"color:{TEXT};font-size:11px;font-weight:bold;"
        )

        header.addWidget(heading)

        if subtitle:
            sub = QLabel(subtitle)
            sub.setStyleSheet(
                f"color:{MUTED};font-size:8px;"
            )
            header.addWidget(sub)

        self.layout_box.addLayout(header)

    def add_content(self, widget, stretch=0):
        self.layout_box.addWidget(widget, stretch)


# ======================================================
# PERFORMANCE CHART
# ======================================================

class PerformanceChart(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumHeight(235)

        self.models = [
            (GRADIENT_BOOSTING, 97.23, CYAN),
            ("Random Forest", 92.62, PURPLE),
            ("Decision Tree", 88.45, ORANGE)
        ]

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        w = self.width()
        h = self.height()

        painter.fillRect(
            self.rect(), QColor(PANEL)
        )

        left = 125
        right = w - 30
        top = 35
        bottom = h - 35

        chart_width = right - left

        # Grid
        for value in [0, 25, 50, 75, 100]:
            x = left + chart_width * value / 100

            painter.setPen(
                QPen(QColor("#20364c"), 1,
                     Qt.PenStyle.DashLine)
            )

            painter.drawLine(
                int(x), top,
                int(x), bottom
            )

            painter.setPen(QColor(MUTED))
            painter.setFont(QFont(FONT_FAMILY, 7))

            painter.drawText(
                QRectF(x - 12, bottom + 8, 30, 15),
                Qt.AlignmentFlag.AlignCenter,
                str(value)
            )

        # Bars
        bar_height = 25
        spacing = 55

        for index, (name, score, color) in enumerate(
            self.models
        ):
            y = top + 15 + index * spacing

            painter.setPen(QColor(TEXT))
            painter.setFont(
                QFont(FONT_FAMILY, 8, QFont.Weight.Bold)
            )

            painter.drawText(
                QRectF(5, y, 112, bar_height),
                Qt.AlignmentFlag.AlignVCenter,
                name
            )

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#172b3e"))

            painter.drawRoundedRect(
                QRectF(
                    left, y + 5,
                    chart_width, 14
                ),
                6, 6
            )

            gradient = QLinearGradient(
                left, y, right, y
            )

            gradient.setColorAt(
                0, QColor(color)
            )
            gradient.setColorAt(
                1, QColor(color).darker(150)
            )

            painter.setBrush(gradient)

            painter.drawRoundedRect(
                QRectF(
                    left, y + 5,
                    chart_width * score / 100, 14
                ),
                6, 6
            )

            painter.setPen(QColor(color))
            painter.setFont(
                QFont(FONT_FAMILY, 9, QFont.Weight.Bold)
            )

            painter.drawText(
                QRectF(
                    right - 3, y - 1,
                    52, 24
                ),
                Qt.AlignmentFlag.AlignVCenter,
                f"{score:.2f}%"
            )

        painter.end()


# ======================================================
# ERROR METRIC CHART
# ======================================================

class ErrorChart(QWidget):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumHeight(175)

        self.values = [
            (GRADIENT_BOOSTING, 3.14, 4.01, CYAN),
            ("Random Forest", 4.90, 6.54, PURPLE),
            ("Decision Tree", 6.10, 8.18, ORANGE)
        ]

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        w = self.width()

        painter.fillRect(
            self.rect(), QColor(PANEL)
        )

        painter.setPen(QColor(MUTED))
        painter.setFont(QFont(FONT_FAMILY, 8))

        painter.drawText(12, 18, "MODEL")
        painter.drawText(170, 18, "MAE")
        painter.drawText(275, 18, "RMSE")

        for index, (name, mae, rmse, color) in enumerate(
            self.values
        ):
            y = 45 + index * 43

            painter.setPen(
                QPen(QColor(BORDER), 1)
            )
            painter.drawLine(
                10, y + 22, w - 10, y + 22
            )

            painter.setPen(QColor(TEXT))
            painter.setFont(
                QFont(FONT_FAMILY, 8, QFont.Weight.Bold)
            )

            painter.drawText(12, y + 8, name)

            painter.setPen(QColor(color))
            painter.drawText(
                170, y + 8, f"{mae:.2f}"
            )
            painter.drawText(
                275, y + 8, f"{rmse:.2f}"
            )

            # Relative error bars
            bar_x = 350
            bar_width = max(30, int((mae / 8.5) * 90))

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#172b3e"))
            painter.drawRoundedRect(
                QRectF(bar_x, y - 1, 100, 7), 3, 3
            )

            painter.setBrush(QColor(color))
            painter.drawRoundedRect(
                QRectF(bar_x, y - 1, bar_width, 7), 3, 3
            )

        painter.end()


# ======================================================
# PERFORMANCE PAGE
# ======================================================

class PerformancePage(QWidget):

    def __init__(self):
        super().__init__()

        self.base_dir = BASE_DIR

        self.dataset_path = os.path.join(
            self.base_dir,
            "data",
            "extended_traffic.csv"
        )

        self.build_ui()

    def build_ui(self):
        self.setStyleSheet(f"""
            QWidget {{
                background:{BG};
                color:{TEXT};
                font-family:{FONT_FAMILY};
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(25, 20, 25, 20)
        root.setSpacing(13)

        # HEADER
        header = QHBoxLayout()

        title_area = QVBoxLayout()
        title_area.setSpacing(4)

        eyebrow = QLabel(
            "AI LABORATORY / MODEL EVALUATION"
        )
        eyebrow.setStyleSheet(
            f"color:{CYAN};font-size:9px;font-weight:bold;"
            "letter-spacing:2px;"
        )

        title = QLabel("AI Performance Laboratory")
        title.setStyleSheet(
            f"color:{TEXT};font-size:25px;font-weight:bold;"
        )

        subtitle = QLabel(
            "Machine learning evaluation, model benchmarking and error analysis"
        )
        subtitle.setStyleSheet(
            f"color:{MUTED};font-size:9px;"
        )

        title_area.addWidget(eyebrow)
        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        badge = QLabel("● MODEL BENCHMARK")
        badge.setStyleSheet(
            f"color:{GREEN};font-size:9px;font-weight:bold;"
        )

        header.addWidget(badge)
        root.addLayout(header)

        # KPI CARDS
        cards = QGridLayout()
        cards.setSpacing(12)

        cards.addWidget(
            MetricCard(
                "BEST MODEL",
                "GB REGRESSOR",
                "Highest R² score",
                CYAN
            ), 0, 0
        )

        cards.addWidget(
            MetricCard(
                "BEST R² SCORE",
                "0.9723",
                GRADIENT_BOOSTING,
                GREEN
            ), 0, 1
        )

        cards.addWidget(
            MetricCard(
                "LOWEST MAE",
                "3.14",
                "Prediction error",
                YELLOW
            ), 0, 2
        )

        cards.addWidget(
            MetricCard(
                "LOWEST RMSE",
                "4.01",
                "Root mean square error",
                PURPLE
            ), 0, 3
        )

        root.addLayout(cards)

        # MAIN CHARTS
        charts = QHBoxLayout()
        charts.setSpacing(13)

        model_panel = SectionPanel(
            "MODEL ACCURACY COMPARISON",
            "R² score comparison across evaluated models"
        )

        model_panel.add_content(
            PerformanceChart(), 1
        )

        charts.addWidget(model_panel, 6)

        info_panel = SectionPanel(
            "EVALUATION PROFILE",
            "Training and test configuration"
        )

        info_rows = [
            ("Algorithm", GRADIENT_BOOSTING),
            ("Dataset", "Extended Traffic"),
            ("Total records", "500"),
            ("Training records", "400"),
            ("Test records", "100"),
            ("Evaluation", "Regression")
        ]

        for label, value in info_rows:
            row = QHBoxLayout()

            left = QLabel(label)
            left.setStyleSheet(
                f"font-size:8px;color:{MUTED};"
            )

            right_label = QLabel(value)
            right_label.setStyleSheet(
                f"font-size:8px;color:{TEXT};font-weight:bold;"
            )
            right_label.setAlignment(
                Qt.AlignmentFlag.AlignRight
            )

            row.addWidget(left)
            row.addStretch()
            row.addWidget(right_label)

            info_panel.layout_box.addLayout(row)

        charts.addWidget(info_panel, 4)
        root.addLayout(charts, 5)

        # ERROR ANALYSIS
        error_panel = SectionPanel(
            "PREDICTION ERROR ANALYSIS",
            "Lower values indicate smaller prediction errors"
        )

        error_panel.add_content(
            ErrorChart()
        )

        root.addWidget(error_panel, 3)

        # FOOTER
        footer = QLabel(
            "SMARTFLOW AI  /  MODEL EVALUATION  /  SYNTHETIC DATASET"
        )
        footer.setStyleSheet(
            "color:#526b83;font-size:8px;font-weight:bold;"
        )

        root.addWidget(footer)

        # Dataset information
        self.dataset_status = QLabel(
            self.get_dataset_status()
        )
        self.dataset_status.setStyleSheet(
            f"color:{MUTED};font-size:8px;"
        )

        root.addWidget(self.dataset_status)

    def get_dataset_status(self):
        if not os.path.exists(self.dataset_path):
            return "Dataset file not found."

        try:
            with open(
                self.dataset_path,
                "r",
                encoding="utf-8-sig"
            ) as file:
                rows = sum(1 for _ in csv.reader(file, delimiter=";")) - 1

            return (
                f"Dataset file detected | "
                f"Records: {max(rows, 0)} | "
                f"Source: local CSV"
            )

        except (OSError, csv.Error):
            return "Dataset exists but could not be read."


# ======================================================
# PLACEHOLDER PAGES
# ======================================================

class PlaceholderPage(QWidget):

    def __init__(self, title, subtitle):
        super().__init__()

        self.setStyleSheet(
            f"background:{BG};color:{TEXT};font-family:{FONT_FAMILY};"
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(35, 35, 35, 35)

        eyebrow = QLabel("SMARTFLOW AI / SYSTEM MODULE")
        eyebrow.setStyleSheet(
            f"color:{CYAN};font-size:9px;font-weight:bold;"
        )

        heading = QLabel(title)
        heading.setStyleSheet(
            f"color:{TEXT};font-size:27px;font-weight:bold;"
        )

        description = QLabel(subtitle)
        description.setStyleSheet(
            f"color:{MUTED};font-size:10px;"
        )

        layout.addWidget(eyebrow)
        layout.addSpacing(10)
        layout.addWidget(heading)
        layout.addWidget(description)
        layout.addStretch()


# ======================================================
# PAGE FACTORY
# ======================================================

def create_pages():

    simulation_page = SimulationView()

    performance_page = PerformancePage()

    if ArchitectureView is not None:
        architecture_page = ArchitectureView()
    else:
        architecture_page = PlaceholderPage(
            "System Architecture",
            "Architecture module could not be imported."
        )

    return [
        PlaceholderPage(
            "Dashboard",
            "Traffic operations overview"
        ),

        PlaceholderPage(
            "Traffic Map",
            "Intelligent road network visualization"
        ),

        PlaceholderPage(
            "AI Predictions",
            "Machine learning prediction center"
        ),

        PlaceholderPage(
            "Route Optimization",
            "Graph-based route optimization"
        ),

        simulation_page,

        performance_page,

        architecture_page
    ]