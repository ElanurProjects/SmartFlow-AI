from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QPushButton, QLabel, QFrame,
    QScrollArea
)
from PySide6.QtCore import Qt


class Sidebar(QWidget):

    def __init__(self, change_page):
        super().__init__()

        self.setFixedWidth(255)
        self.change_page = change_page
        self.active_index = 0

        self.setStyleSheet("""
            QWidget {
                background: #0b1729;
                color: #e5e7eb;
                font-family: Segoe UI;
            }

            QPushButton {
                background: transparent;
                color: #94a3b8;
                border: none;
                text-align: left;
                padding: 12px 13px;
                font-size: 13px;
                border-radius: 8px;
            }

            QPushButton:hover {
                background: #172b43;
                color: #7dd3fc;
            }

            QPushButton[active="true"] {
                background: #123653;
                color: #38bdf8;
                font-weight: bold;
                border-left: 3px solid #38bdf8;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 24, 14, 18)
        layout.setSpacing(7)

        logo = QLabel("◈  SMARTFLOW")
        logo.setStyleSheet("""
            font-size: 22px;
            font-weight: bold;
            color: #38bdf8;
            padding: 5px;
        """)
        layout.addWidget(logo)

        ai_label = QLabel("ARTIFICIAL INTELLIGENCE")
        ai_label.setStyleSheet("""
            font-size: 9px;
            color: #64748b;
            letter-spacing: 2px;
            padding-left: 8px;
        """)
        layout.addWidget(ai_label)

        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet(
            "background: #263d59; border: none; margin-top: 12px;"
        )
        layout.addWidget(separator)

        section = QLabel("  MAIN MENU")
        section.setStyleSheet("""
            color: #64748b;
            font-size: 10px;
            font-weight: bold;
            padding-top: 15px;
            padding-bottom: 5px;
        """)
        layout.addWidget(section)

        menu_items = [
            ("▦   Dashboard", 0),
            ("◉   Traffic Map", 1),
            ("◈   AI Predictions", 2),
            ("⇄   Route Optimization", 3),
            ("▷   Traffic Simulation", 4),
            ("◥   Performance Analysis", 5),
            ("⌘   System Architecture", 6),
            ("◉   System Monitor", 7),
            ("▤   Traffic Analytics", 8),
            ("⚡   Decision Center", 9),
            ("◷   Event History", 10),
            ("⇅   Traffic Sorting Center", 11),
            ("⌘   MIPS Assembly Center", 12),
            ("◷   Route History", 13),
            ("🚗   Vehicle Counting Center", 14),
        ]

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarPolicy.ScrollBarAlwaysOff
        )
        scroll.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: #0b1729;
                width: 6px;
            }
            QScrollBar::handle:vertical {
                background: #29445f;
                border-radius: 3px;
            }
        """)

        menu_container = QWidget()
        menu_layout = QVBoxLayout(menu_container)
        menu_layout.setContentsMargins(0, 0, 0, 0)
        menu_layout.setSpacing(7)

        self.buttons = []

        for title, index in menu_items:
            button = QPushButton(title)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setMinimumHeight(42)
            button.setProperty("active", index == 0)

            button.clicked.connect(
                lambda checked=False, i=index: self.select_page(i)
            )

            menu_layout.addWidget(button)
            self.buttons.append(button)

        menu_layout.addStretch()
        scroll.setWidget(menu_container)
        layout.addWidget(scroll, 1)

        status_line = QLabel("●  ALL SYSTEMS READY")
        status_line.setStyleSheet("""
            color: #22c55e;
            font-size: 10px;
            font-weight: bold;
            padding: 10px 5px;
        """)
        layout.addWidget(status_line)

        footer = QLabel("SMARTFLOW AI  |  VERSION 1.0")
        footer.setStyleSheet("""
            color: #475569;
            font-size: 9px;
            padding: 5px;
        """)
        layout.addWidget(footer)

    def select_page(self, index):
        self.active_index = index

        for i, button in enumerate(self.buttons):
            button.setProperty("active", i == index)
            button.style().unpolish(button)
            button.style().polish(button)

        self.change_page(index)