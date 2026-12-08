import math

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QGridLayout
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont


BG = "#07111f"
PANEL = "#0d1b2c"
BORDER = "#1b344d"
CYAN = "#32c5f4"
BLUE = "#168bd0"
PURPLE = "#a78bfa"
GREEN = "#25d69a"
ORANGE = "#f6ad45"
RED = "#ff5d70"
TEXT = "#e8f3fc"
MUTED = "#7891aa"
FONT_FAMILY = "Segoe UI"


class ArchitectureCanvas(QWidget):

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(460)
        self.phase = 0

        timer = QTimer(self)
        timer.timeout.connect(self.animate)
        timer.start(50)

    def animate(self):
        self.phase += 1
        self.update()

    def draw_block(self, p, rect, title, subtitle, color, lines=None):
        x, y, w, h = rect

        p.setPen(QPen(QColor(color), 1.5))
        p.setBrush(QColor("#101f33"))
        p.drawRoundedRect(x, y, w, h, 12, 12)

        p.fillRect(x + 1, y + 1, 5, h - 2, QColor(color))

        p.setPen(QColor(color))
        p.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
        p.drawText(x + 18, y + 28, title)

        p.setPen(QColor(TEXT))
        p.setFont(QFont(FONT_FAMILY, 9))
        p.drawText(x + 18, y + 50, subtitle)

        if lines:
            p.setPen(QColor(MUTED))
            p.setFont(QFont(FONT_FAMILY, 8))
            for i, line in enumerate(lines):
                p.drawText(x + 18, y + 76 + i * 19, line)

    def draw_arrow(self, p, x1, y1, x2, y2, color):
        p.setPen(QPen(QColor(color), 2))
        p.drawLine(x1, y1, x2, y2)

        angle = math.atan2(y2 - y1, x2 - x1)
        size = 8

        p.drawLine(
            x2, y2,
            x2 - size * math.cos(angle - 0.5),
            y2 - size * math.sin(angle - 0.5)
        )
        p.drawLine(
            x2, y2,
            x2 - size * math.cos(angle + 0.5),
            y2 - size * math.sin(angle + 0.5)
        )

        # Animated data particle
        t = (self.phase % 100) / 100
        px = x1 + (x2 - x1) * t
        py = y1 + (y2 - y1) * t

        p.setPen(Qt.NoPen)
        p.setBrush(QColor(color))
        p.drawEllipse(int(px - 3), int(py - 3), 6, 6)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        p.fillRect(self.rect(), QColor(BG))

        width = self.width()

        # Background grid
        p.setPen(QPen(QColor("#11253a"), 1))

        for x in range(0, width, 28):
            p.drawLine(x, 0, x, self.height())

        for y in range(0, self.height(), 28):
            p.drawLine(0, y, width, y)

        # Section label
        p.setPen(QColor(CYAN))
        p.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
        p.drawText(20, 30, "SYSTEM DATA FLOW")

        p.setPen(QColor(MUTED))
        p.setFont(QFont(FONT_FAMILY, 8))
        p.drawText(
            20, 48,
            "MULTI-LAYER COMPUTATIONAL ARCHITECTURE"
        )

        margin = 20
        gap = 18
        block_w = (width - margin * 2 - gap * 3) // 4

        y = 100
        h = 210

        xs = [
            margin,
            margin + block_w + gap,
            margin + 2 * (block_w + gap),
            margin + 3 * (block_w + gap)
        ]

        self.draw_block(
            p, (xs[0], y, block_w, h),
            "01 / DATA INPUT",
            "Input Layer",
            CYAN,
            [
                "Traffic dataset",
                "Road identifiers",
                "Density values",
                "Feature extraction",
                "Data normalization"
            ]
        )

        self.draw_block(
            p, (xs[1], y, block_w, h),
            "02 / AI ENGINE",
            "Python Processing",
            PURPLE,
            [
                "Gradient Boosting",
                "Model inference",
                "Risk estimation",
                "Prediction output",
                "MAE / RMSE evaluation"
            ]
        )

        self.draw_block(
            p, (xs[2], y, block_w, h),
            "03 / ALGORITHM",
            "C++ Processing",
            GREEN,
            [
                "Graph representation",
                "Node / Edge",
                "Weighted roads",
                "Dijkstra algorithm",
                "Shortest path"
            ]
        )

        self.draw_block(
            p, (xs[3], y, block_w, h),
            "04 / OUTPUT",
            "Decision Layer",
            ORANGE,
            [
                "Risk classification",
                "Route calculation",
                "Traffic visualization",
                "Decision support",
                "Desktop interface"
            ]
        )

        # Connections
        cy = y + h // 2

        for i in range(3):
            self.draw_arrow(
                p,
                xs[i] + block_w,
                cy,
                xs[i + 1],
                cy,
                [CYAN, PURPLE, GREEN][i]
            )

        # Lower architecture strip
        lower_y = 350

        p.setPen(QPen(QColor(BORDER), 1))
        p.setBrush(QColor(PANEL))
        p.drawRoundedRect(
            20, lower_y,
            width - 40, 90,
            12, 12
        )

        p.setPen(QColor(CYAN))
        p.setFont(QFont(FONT_FAMILY, 9, QFont.Bold))
        p.drawText(38, lower_y + 25, "INTEGRATION FLOW")

        labels = [
            ("PYTHON", PURPLE),
            ("FILE BRIDGE", CYAN),
            ("C++", GREEN),
            ("QT DESKTOP", ORANGE)
        ]

        start_x = 38
        item_width = (width - 80) // 4

        for i, (name, color) in enumerate(labels):
            xx = start_x + i * item_width

            p.setPen(QColor(color))
            p.setFont(QFont(FONT_FAMILY, 10, QFont.Bold))
            p.drawText(xx, lower_y + 52, name)

            p.setPen(QColor(MUTED))
            p.setFont(QFont(FONT_FAMILY, 8))

            descriptions = [
                "AI prediction",
                "Data exchange",
                "Route engine",
                "User interface"
            ]

            p.drawText(xx, lower_y + 70, descriptions[i])

        # Footer
        p.setPen(QColor(MUTED))
        p.setFont(QFont(FONT_FAMILY, 8))
        p.drawText(
            20, self.height() - 12,
            "ILLUSTRATIVE SYSTEM ARCHITECTURE | LOCAL COMPUTATION"
        )


class ArchitectureView(QWidget):

    def __init__(self):
        super().__init__()

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {BG};
                color: {TEXT};
                font-family: {FONT_FAMILY};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(18)

        # Header
        header = QHBoxLayout()

        title_area = QVBoxLayout()

        title = QLabel("SYSTEM ARCHITECTURE")
        title.setStyleSheet("""
            font-size: 25px;
            font-weight: bold;
            color: #e8f3fc;
        """)

        subtitle = QLabel(
            "Computational structure / component interaction / data flow"
        )
        subtitle.setStyleSheet(f"color: {MUTED}; font-size: 11px;")

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        status = QLabel("  ARCHITECTURE ACTIVE  ")
        status.setStyleSheet(f"""
            QLabel {{
                color: {GREEN};
                border: 1px solid {GREEN};
                padding: 8px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 10px;
            }}
        """)

        header.addWidget(status)
        layout.addLayout(header)

        # Architecture canvas
        canvas_frame = QFrame()
        canvas_frame.setStyleSheet(f"""
            QFrame {{
                background: {BG};
                border: 1px solid {BORDER};
                border-radius: 14px;
            }}
        """)

        canvas_layout = QVBoxLayout(canvas_frame)
        canvas_layout.setContentsMargins(5, 5, 5, 5)

        self.canvas = ArchitectureCanvas()
        canvas_layout.addWidget(self.canvas)

        layout.addWidget(canvas_frame, 4)

        # Bottom cards
        bottom = QGridLayout()
        bottom.setSpacing(12)

        modules = [
            ("AI COMPUTATION", "Python + Scikit-learn", PURPLE,
             "Predictive model and traffic risk estimation."),
            ("PATHFINDING", "C++ + Dijkstra", GREEN,
             "Weighted graph and shortest-path computation."),
            ("DATA EXCHANGE", "Local file bridge", CYAN,
             "Prediction values transferred between components."),
            ("INTERFACE", "PySide6 desktop", ORANGE,
             "Visualization and control of system modules.")
        ]

        for i, (name, tech, color, desc) in enumerate(modules):

            card = QFrame()
            card.setStyleSheet(f"""
                QFrame {{
                    background-color: {PANEL};
                    border: 1px solid {BORDER};
                    border-radius: 10px;
                }}
            """)

            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(14, 12, 14, 12)
            card_layout.setSpacing(6)

            name_label = QLabel(name)
            name_label.setStyleSheet(
                f"color: {color}; font-size: 10px; font-weight: bold;"
            )

            tech_label = QLabel(tech)
            tech_label.setStyleSheet(
                "font-size: 13px; font-weight: bold; color: #e8f3fc;"
            )

            desc_label = QLabel(desc)
            desc_label.setWordWrap(True)
            desc_label.setStyleSheet(
                f"font-size: 10px; color: {MUTED};"
            )

            card_layout.addWidget(name_label)
            card_layout.addWidget(tech_label)
            card_layout.addWidget(desc_label)

            bottom.addWidget(card, i // 2, i % 2)

        layout.addLayout(bottom, 2)

