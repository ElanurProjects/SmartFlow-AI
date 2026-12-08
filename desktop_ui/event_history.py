
import json
from datetime import datetime
from pathlib import Path

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QTextEdit, QLineEdit,
    QComboBox, QGridLayout, QListWidget,
    QListWidgetItem
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor

from event_logger import EventLogger


BASE_DIR = Path(__file__).resolve().parent.parent
EVENT_PATH = BASE_DIR / "data" / "traffic_events.json"

BG = "#07111f"
PANEL = "#0d1b2c"
BORDER = "#1b344d"
CYAN = "#32c5f4"
GREEN = "#25d69a"
ORANGE = "#f6ad45"
RED = "#ff5d70"
PURPLE = "#a78bfa"
TEXT = "#e8f3fc"
MUTED = "#7891aa"

ALL_EVENTS = "ALL EVENTS"
ALL_ROADS = "ALL ROADS"


class EventHistory(QWidget):

    def __init__(self):
        super().__init__()

        self.logger = EventLogger()
        self.all_logs = []
        self.selected_event = None

        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: Segoe UI;
            }}

            QPushButton {{
                background: #102b42;
                color: {CYAN};
                border: 1px solid {BORDER};
                border-radius: 7px;
                padding: 10px 15px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: #17415e;
                border: 1px solid {CYAN};
            }}

            QLineEdit, QComboBox {{
                background: #091727;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 7px;
                padding: 10px;
            }}

            QComboBox QAbstractItemView {{
                background: {PANEL};
                color: {TEXT};
                selection-background-color: #16466a;
            }}

            QListWidget {{
                background: #091727;
                border: 1px solid {BORDER};
                border-radius: 9px;
                padding: 7px;
                outline: none;
            }}

            QListWidget::item {{
                padding: 9px;
                border-bottom: 1px solid #172b40;
            }}

            QListWidget::item:selected {{
                background: #123650;
            }}

            QTextEdit {{
                background: #091727;
                color: {TEXT};
                border: 1px solid {BORDER};
                border-radius: 9px;
                padding: 12px;
                font-family: Consolas;
                font-size: 11px;
            }}
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(13)

        # HEADER
        header = QHBoxLayout()
        title_area = QVBoxLayout()

        title = QLabel("SMARTFLOW AI | EVENT CENTER")
        title.setStyleSheet(
            "font-size: 24px; font-weight: bold; color: #e8f3fc;"
        )

        subtitle = QLabel(
            "Live traffic incidents / AI alerts / operational history"
        )
        subtitle.setStyleSheet(f"color: {MUTED}; font-size: 10px;")

        title_area.addWidget(title)
        title_area.addWidget(subtitle)

        header.addLayout(title_area)
        header.addStretch()

        self.connection_status = QLabel(" EVENT CENTER ")
        self.connection_status.setStyleSheet(f"""
            color: {GREEN};
            border: 1px solid {GREEN};
            border-radius: 5px;
            padding: 7px;
            font-size: 9px;
            font-weight: bold;
        """)

        header.addWidget(self.connection_status)
        root.addLayout(header)

        # METRICS
        metrics = QGridLayout()
        metrics.setSpacing(10)

        self.total_card = self.create_metric("TOTAL EVENTS", "0", CYAN)
        self.critical_card = self.create_metric("CRITICAL", "0", RED)
        self.high_card = self.create_metric("HIGH PRIORITY", "0", ORANGE)
        self.system_card = self.create_metric("SYSTEM LOGS", "0", PURPLE)

        for i, card in enumerate([
            self.total_card,
            self.critical_card,
            self.high_card,
            self.system_card
        ]):
            metrics.addWidget(card, 0, i)

        root.addLayout(metrics)

        # FILTERS
        filter_frame = self.create_panel()
        filter_layout = QHBoxLayout(filter_frame)
        filter_layout.setContentsMargins(12, 10, 12, 10)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Search road, event, description..."
        )
        self.search_input.textChanged.connect(self.apply_filters)

        self.filter_select = QComboBox()
        self.filter_select.addItems([
            ALL_EVENTS,
            "CRITICAL",
            "HIGH",
            "WARNING",
            "INFO",
            "SUCCESS",
            "SYSTEM"
        ])
        self.filter_select.currentTextChanged.connect(
            self.apply_filters
        )

        self.road_select = QComboBox()
        self.road_select.addItems([
            ALL_ROADS,
            "R1", "R2", "R3", "R4", "R5", "R6", "R7"
        ])
        self.road_select.currentTextChanged.connect(
            self.apply_filters
        )

        refresh_button = QPushButton("↻ REFRESH")
        refresh_button.clicked.connect(self.load_logs)

        filter_layout.addWidget(self.search_input, 3)
        filter_layout.addWidget(self.filter_select, 1)
        filter_layout.addWidget(self.road_select, 1)
        filter_layout.addWidget(refresh_button)

        root.addWidget(filter_frame)

        # CONTENT
        content = QHBoxLayout()
        content.setSpacing(12)

        event_frame = self.create_panel()
        event_layout = QVBoxLayout(event_frame)
        event_layout.setContentsMargins(13, 12, 13, 12)

        event_header = QHBoxLayout()

        event_title = QLabel("LIVE EVENT STREAM")
        event_title.setStyleSheet(
            f"color: {CYAN}; font-size: 11px; font-weight: bold;"
        )

        self.visible_count = QLabel("0 RECORDS")
        self.visible_count.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        event_header.addWidget(event_title)
        event_header.addStretch()
        event_header.addWidget(self.visible_count)

        event_layout.addLayout(event_header)

        self.event_list = QListWidget()
        self.event_list.itemClicked.connect(self.show_event_details)
        event_layout.addWidget(self.event_list)

        content.addWidget(event_frame, 3)

        detail_frame = self.create_panel()
        detail_layout = QVBoxLayout(detail_frame)
        detail_layout.setContentsMargins(14, 13, 14, 13)

        detail_title = QLabel("EVENT INSPECTOR")
        detail_title.setStyleSheet(
            f"color: {PURPLE}; font-size: 11px; font-weight: bold;"
        )
        detail_layout.addWidget(detail_title)

        self.detail_type = QLabel("NO EVENT SELECTED")
        self.detail_type.setWordWrap(True)
        self.detail_type.setStyleSheet(
            f"font-size: 16px; font-weight: bold; color: {TEXT};"
        )
        detail_layout.addWidget(self.detail_type)

        self.detail_text = QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setPlaceholderText(
            "Select an event to inspect its full record."
        )
        detail_layout.addWidget(self.detail_text)

        content.addWidget(detail_frame, 2)
        root.addLayout(content, 1)

        # FOOTER
        footer = QHBoxLayout()

        footer_label = QLabel(
            "SMARTFLOW AI / REAL-TIME INCIDENT MANAGEMENT"
        )
        footer_label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        self.last_refresh = QLabel("WAITING FOR DATA")
        self.last_refresh.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        footer.addWidget(footer_label)
        footer.addStretch()
        footer.addWidget(self.last_refresh)

        root.addLayout(footer)

        self.load_logs()

        self.refresh_timer = QTimer(self)
        self.refresh_timer.timeout.connect(self.load_logs)
        self.refresh_timer.start(5000)

    # -------------------------------------------------
    # UI HELPERS
    # -------------------------------------------------

    def create_panel(self):
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 10px;
            }}
        """)
        return frame

    def create_metric(self, title, value, color):
        card = self.create_panel()
        card.setMinimumHeight(82)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 9, 12, 9)

        heading = QLabel(title)
        heading.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; font-weight: bold;"
        )

        number = QLabel(value)
        number.setStyleSheet(
            f"color: {color}; font-size: 22px; font-weight: bold;"
        )

        layout.addWidget(heading)
        layout.addWidget(number)

        card.value_label = number
        return card

    # -------------------------------------------------
    # EVENT CLASSIFICATION
    # -------------------------------------------------

    def classify_event(self, event):
        if isinstance(event, dict):
            severity = str(event.get("severity", "")).upper()

            if severity == "CRITICAL":
                return "CRITICAL", RED

            if severity == "HIGH":
                return "HIGH", ORANGE

            return "WARNING", ORANGE

        text = str(event).lower()

        if any(word in text for word in [
            "error", "exception", "failed", "failure", "traceback"
        ]):
            return "ERROR", RED

        if any(word in text for word in [
            "warning", "warn", "critical", "risk"
        ]):
            return "WARNING", ORANGE

        if any(word in text for word in [
            "success", "completed", "started", "calculated"
        ]):
            return "SUCCESS", GREEN

        return "INFO", CYAN

    # -------------------------------------------------
    # DATA LOADING
    # -------------------------------------------------

    def load_traffic_events(self):
        if not EVENT_PATH.exists():
            return []

        try:
            with open(EVENT_PATH, "r", encoding="utf-8") as file:
                data = json.load(file)

            return data if isinstance(data, list) else []

        except (OSError, ValueError):
            return []

    def load_logs(self):
        try:
            system_logs = self.logger.read_logs() or []
            traffic_events = self.load_traffic_events()

            self.all_logs = (
                [{"record_type": "SYSTEM", "message": str(log)}
                 for log in system_logs]
                +
                [{"record_type": "TRAFFIC", **event}
                 for event in traffic_events
                 if isinstance(event, dict)]
            )

            self.connection_status.setText(" EVENT CENTER CONNECTED ")

        except Exception as error:
            self.all_logs = []
            self.connection_status.setText(" READ ERROR ")
            self.detail_text.setPlainText(str(error))

        self.update_metrics()
        self.apply_filters()

        self.last_refresh.setText(
            "LAST REFRESH: " + datetime.now().strftime("%H:%M:%S")
        )

    def update_metrics(self):
        traffic = [
            log for log in self.all_logs
            if log.get("record_type") == "TRAFFIC"
        ]

        system = [
            log for log in self.all_logs
            if log.get("record_type") == "SYSTEM"
        ]

        critical = sum(
            str(log.get("severity", "")).upper() == "CRITICAL"
            for log in traffic
        )

        high = sum(
            str(log.get("severity", "")).upper() == "HIGH"
            for log in traffic
        )

        self.total_card.value_label.setText(str(len(self.all_logs)))
        self.critical_card.value_label.setText(str(critical))
        self.high_card.value_label.setText(str(high))
        self.system_card.value_label.setText(str(len(system)))

    # -------------------------------------------------
    # FILTER HELPERS
    # -------------------------------------------------

    @staticmethod
    def matches_search(label, search):
        return not search or search in label.lower()

    @staticmethod
    def matches_traffic_type(selected_type, event_type):
        if selected_type == "SYSTEM":
            return False

        if selected_type in (ALL_EVENTS, "SYSTEM"):
            return True

        return selected_type == event_type

    @staticmethod
    def matches_system_type(selected_type, event_type):
        return selected_type in (ALL_EVENTS, "SYSTEM", event_type)

    @staticmethod
    def matches_road(selected_road, road):
        return selected_road == ALL_ROADS or road == selected_road

    def build_traffic_label(self, log, event_type, road):
        return (
            f'[{event_type}] [{road}] '
            f'{log.get("event_type", "TRAFFIC EVENT")} - '
            f'{log.get("description", "")}'
        )

    def build_system_label(self, log, event_type):
        return f'[SYSTEM] [{event_type}] {log.get("message", "")}'

    def prepare_traffic_event(self, log, selected_type, selected_road):
        event_type, color = self.classify_event(log)
        road = str(log.get("road", "UNKNOWN"))

        if not self.matches_traffic_type(selected_type, event_type):
            return None

        if not self.matches_road(selected_road, road):
            return None

        label = self.build_traffic_label(log, event_type, road)
        return label, color

    def prepare_system_event(self, log, selected_type, selected_road):
        event_type, _ = self.classify_event(
            log.get("message", "")
        )

        if not self.matches_system_type(selected_type, event_type):
            return None

        if selected_road != ALL_ROADS:
            return None

        label = self.build_system_label(log, event_type)
        return label, PURPLE

    def prepare_event_display(self, log, selected_type, selected_road):
        if log.get("record_type") == "TRAFFIC":
            return self.prepare_traffic_event(
                log, selected_type, selected_road
            )

        return self.prepare_system_event(
            log, selected_type, selected_road
        )

    def add_event_to_list(self, log, label, color):
        item = QListWidgetItem(label)
        item.setForeground(QColor(color))
        item.setData(Qt.UserRole, log)
        self.event_list.addItem(item)

    def show_empty_filter_result(self):
        self.detail_type.setText("NO MATCHING EVENTS")
        self.detail_text.setPlainText(
            "No records match the current search and filters."
        )

    # -------------------------------------------------
    # FILTERING
    # -------------------------------------------------

    def apply_filters(self):
        search = self.search_input.text().strip().lower()
        selected_type = self.filter_select.currentText()
        selected_road = self.road_select.currentText()

        self.event_list.clear()

        for log in reversed(self.all_logs):
            display_data = self.prepare_event_display(
                log, selected_type, selected_road
            )

            if display_data is None:
                continue

            label, color = display_data

            if not self.matches_search(label, search):
                continue

            self.add_event_to_list(log, label, color)

        self.visible_count.setText(
            f"{self.event_list.count()} RECORDS"
        )

        if self.event_list.count() == 0:
            self.show_empty_filter_result()

    # -------------------------------------------------
    # EVENT DETAILS
    # -------------------------------------------------

    def show_traffic_event_details(self, event):
        event_type, color = self.classify_event(event)

        self.detail_type.setText(
            f'{event_type} | {event.get("road", "UNKNOWN")}'
        )

        details = (
            f"EVENT TYPE\n{event.get('event_type', 'UNKNOWN')}\n\n"
            f"ROAD\n{event.get('road', 'UNKNOWN')}\n\n"
            f"SEVERITY\n{event.get('severity', 'UNKNOWN')}\n\n"
            f"DESCRIPTION\n{event.get('description', '')}\n\n"
            f"RECOMMENDED ACTION\n"
            f"{event.get('recommended_action', '')}\n\n"
            f"SOURCE\n{event.get('source', 'UNKNOWN')}\n\n"
            f"TIMESTAMP\n{event.get('timestamp', 'UNKNOWN')}\n\n"
            f"EVENT ID\n{event.get('event_id', 'UNKNOWN')}"
        )

        return details, color

    def show_system_event_details(self, event):
        event_type, color = self.classify_event(
            event.get("message", "")
        )

        self.detail_type.setText("SYSTEM LOG | " + event_type)

        return event.get("message", ""), color

    def show_event_details(self, item):
        event = item.data(Qt.UserRole)

        if not isinstance(event, dict):
            return

        self.selected_event = event

        if event.get("record_type") == "TRAFFIC":
            details, color = self.show_traffic_event_details(event)
        else:
            details, color = self.show_system_event_details(event)

        self.detail_type.setStyleSheet(
            f"font-size: 16px; font-weight: bold; color: {color};"
        )

        self.detail_text.setPlainText(details)
