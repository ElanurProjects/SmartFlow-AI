import os
from datetime import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QFrame, QPushButton, QScrollArea, QProgressBar,
    QSizePolicy
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QPen, QFont

from traffic_map import TrafficMapWidget
from ai_engine.traffic_data_manager import (
    TrafficDataManager,
    TrafficDataError
)


BG = "#07111f"
PANEL = "#0d1b2c"
PANEL_ALT = "#102239"
BORDER = "#1b344d"
CYAN = "#32c5f4"
BLUE = "#168bd0"
TEXT = "#e8f3fc"
MUTED = "#7891aa"
GREEN = "#25d69a"
ORANGE = "#f6ad45"
RED = "#ff5d70"
PURPLE = "#a78bfa"
FONT_FAMILY = "Segoe UI"


class RiskChart(QWidget):

    def __init__(self):
        super().__init__()
        self.setMinimumHeight(175)
        self.values = {}

    def set_data(self, predictions):
        self.values = predictions.copy()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(PANEL))

        if not self.values:
            painter.setPen(QColor(MUTED))
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "AWAITING PREDICTION DATA"
            )
            return

        roads = sorted(self.values.keys())

        left, right, top, bottom = 38, 15, 20, 30
        width = max(1, self.width() - left - right)
        height = max(1, self.height() - top - bottom)

        for level in (0, 25, 50, 75, 100):
            y = top + height - height * level / 100

            painter.setPen(
                QPen(
                    QColor("#20364d"),
                    1,
                    Qt.PenStyle.DashLine
                )
            )
            painter.drawLine(
                left, int(y),
                self.width() - right, int(y)
            )

            painter.setPen(QColor(MUTED))
            painter.setFont(QFont(FONT_FAMILY, 8))
            painter.drawText(2, int(y + 4), str(level))

        gap = width / len(roads)
        bar_width = min(42, gap * 0.48)

        for index, road in enumerate(roads):
            value = self.values[road]
            category = TrafficDataManager.classify_risk(value)
            color = self.category_color(category)

            x = left + index * gap + (gap - bar_width) / 2
            bar_height = height * value / 100
            y = top + height - bar_height

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#1b3046"))
            painter.drawRoundedRect(
                int(x), top, int(bar_width),
                height, 4, 4
            )

            painter.setBrush(color)
            painter.drawRoundedRect(
                int(x), int(y),
                int(bar_width),
                max(3, int(bar_height)),
                4, 4
            )

            painter.setPen(QColor(TEXT))
            painter.setFont(
                QFont(FONT_FAMILY, 8, QFont.Weight.Bold)
            )
            painter.drawText(
                int(x - 5),
                max(13, int(y - 5)),
                f"{value:.0f}%"
            )

            painter.setPen(QColor(MUTED))
            painter.setFont(QFont(FONT_FAMILY, 8))
            painter.drawText(
                int(x - 3),
                self.height() - 8,
                road
            )

    @staticmethod
    def category_color(category):
        colors = {
            TrafficDataManager.LOW: QColor(GREEN),
            TrafficDataManager.MEDIUM: QColor(ORANGE),
            TrafficDataManager.HIGH: QColor("#fb923c"),
            TrafficDataManager.CRITICAL: QColor(RED)
        }
        return colors.get(category, QColor(MUTED))


class MetricTile(QFrame):

    def __init__(self, title, value, subtitle, accent):
        super().__init__()

        self.setStyleSheet(f"""
            QFrame {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 8px;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)
        layout.setSpacing(4)

        top = QHBoxLayout()

        heading = QLabel(title)
        heading.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; "
            "font-weight: bold; letter-spacing: 1px;"
        )

        indicator = QLabel("●")
        indicator.setStyleSheet(
            f"color: {accent}; font-size: 9px;"
        )

        top.addWidget(heading)
        top.addStretch()
        top.addWidget(indicator)

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet(
            f"color: {accent}; font-size: 22px; "
            "font-weight: bold;"
        )

        description = QLabel(subtitle)
        description.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        layout.addLayout(top)
        layout.addWidget(self.value_label)
        layout.addWidget(description)


class Dashboard(QWidget):

    def __init__(self):
        super().__init__()

        self.predictions = {}
        self.last_update = None
        self.data_valid = False

        self.setStyleSheet(f"""
            QWidget {{
                background: {BG};
                color: {TEXT};
                font-family: {FONT_FAMILY};
            }}

            QFrame#panel {{
                background: {PANEL};
                border: 1px solid {BORDER};
                border-radius: 9px;
            }}

            QLabel#sectionTitle {{
                color: {TEXT};
                font-size: 12px;
                font-weight: bold;
                letter-spacing: 0.5px;
            }}

            QLabel#sectionMeta {{
                color: {MUTED};
                font-size: 9px;
                letter-spacing: 1px;
            }}

            QScrollArea {{
                border: none;
                background: transparent;
            }}

            QScrollBar:vertical {{
                background: {BG};
                width: 7px;
                margin: 0;
            }}

            QScrollBar::handle:vertical {{
                background: #294660;
                border-radius: 3px;
                min-height: 25px;
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0;
            }}

            QPushButton {{
                background: #0b3650;
                color: {CYAN};
                border: 1px solid #17618a;
                border-radius: 5px;
                padding: 7px 11px;
                font-size: 9px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background: #105174;
                border-color: {CYAN};
            }}

            QProgressBar {{
                background: #20364c;
                border: none;
                border-radius: 3px;
                height: 5px;
            }}

            QProgressBar::chunk {{
                background: {CYAN};
                border-radius: 3px;
            }}
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)

        content = QWidget()
        content.setMinimumWidth(780)

        root = QVBoxLayout(content)
        root.setContentsMargins(20, 17, 20, 20)
        root.setSpacing(12)

        scroll.setWidget(content)

        # TOP CONTROL BAR

        topbar = QHBoxLayout()
        topbar.setSpacing(10)

        brand = QLabel("SMARTFLOW")
        brand.setStyleSheet(
            f"color: {CYAN}; font-size: 20px; "
            "font-weight: bold; letter-spacing: 2px;"
        )

        ai_label = QLabel("AI TRAFFIC CONTROL")
        ai_label.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; "
            "letter-spacing: 1.5px;"
        )

        topbar.addWidget(brand)
        topbar.addWidget(ai_label)
        topbar.addStretch()

        self.feed_status = QLabel("●  CHECKING AI DATA")
        self.feed_status.setStyleSheet(
            f"color: {ORANGE}; font-size: 9px; "
            "font-weight: bold;"
        )

        refresh_button = QPushButton("↻  REFRESH")
        refresh_button.clicked.connect(self.load_data)

        topbar.addWidget(self.feed_status)
        topbar.addSpacing(12)
        topbar.addWidget(refresh_button)

        root.addLayout(topbar)

        # TITLE AREA

        title_row = QHBoxLayout()

        title_group = QVBoxLayout()
        title_group.setSpacing(3)

        title = QLabel("Traffic Operations Center")
        title.setStyleSheet(
            f"color: {TEXT}; font-size: 21px; "
            "font-weight: bold;"
        )

        subtitle = QLabel(
            "NETWORK OVERVIEW  /  AI PREDICTION  /  ROUTE INTELLIGENCE"
        )
        subtitle.setStyleSheet(
            f"color: {MUTED}; font-size: 9px; "
            "letter-spacing: 1px;"
        )

        title_group.addWidget(title)
        title_group.addWidget(subtitle)

        self.system_status = QLabel("DATA STATUS  ●  CHECKING")
        self.system_status.setStyleSheet(f"""
            color: {ORANGE};
            background: #302719;
            border: 1px solid #76552a;
            border-radius: 5px;
            padding: 8px 11px;
            font-size: 9px;
            font-weight: bold;
        """)

        title_row.addLayout(title_group)
        title_row.addStretch()
        title_row.addWidget(self.system_status)

        root.addLayout(title_row)

        # METRIC BAND

        metrics = QHBoxLayout()
        metrics.setSpacing(9)

        self.road_metric = MetricTile(
            "ANALYZED ROADS", "0",
            "Validated network roads", CYAN
        )

        self.average_metric = MetricTile(
            "AVERAGE RISK", "0%",
            "AI predicted density-based risk", ORANGE
        )

        self.critical_metric = MetricTile(
            "CRITICAL ROADS", "0",
            "Risk category: CRITICAL", RED
        )

        self.model_metric = MetricTile(
            "ACTIVE MODEL", "GB",
            "Gradient Boosting Regressor", PURPLE
        )

        for tile in (
            self.road_metric,
            self.average_metric,
            self.critical_metric,
            self.model_metric
        ):
            metrics.addWidget(tile, 1)

        root.addLayout(metrics)

        # MAIN COMMAND CENTER

        center = QHBoxLayout()
        center.setSpacing(11)

        map_panel = self.create_panel()
        map_layout = QVBoxLayout(map_panel)
        map_layout.setContentsMargins(13, 12, 13, 11)
        map_layout.setSpacing(9)

        map_header = QHBoxLayout()

        map_heading = QLabel("NETWORK TOPOLOGY")
        map_heading.setObjectName("sectionTitle")

        map_meta = QLabel("TRAFFIC NETWORK / AI OVERLAY")
        map_meta.setObjectName("sectionMeta")

        map_header.addWidget(map_heading)
        map_header.addStretch()
        map_header.addWidget(map_meta)

        map_layout.addLayout(map_header)
        map_layout.addWidget(self.create_separator())

        self.traffic_map = TrafficMapWidget()
        self.traffic_map.setMinimumHeight(350)
        self.traffic_map.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        map_layout.addWidget(self.traffic_map, 1)

        map_footer = QHBoxLayout()

        map_note = QLabel(
            "SCHEMATIC NETWORK  |  AI-BASED ROAD RISK"
        )
        map_note.setObjectName("sectionMeta")

        map_footer.addWidget(map_note)
        map_footer.addStretch()

        map_layout.addLayout(map_footer)

        center.addWidget(map_panel, 7)

        # RIGHT INTELLIGENCE PANEL

        intelligence = self.create_panel()
        intelligence.setMinimumWidth(245)
        intelligence.setMaximumWidth(310)

        intel_layout = QVBoxLayout(intelligence)
        intel_layout.setContentsMargins(13, 12, 13, 12)
        intel_layout.setSpacing(9)

        intel_title = QLabel("AI INTELLIGENCE")
        intel_title.setObjectName("sectionTitle")

        intel_subtitle = QLabel("ROAD RISK MONITOR")
        intel_subtitle.setObjectName("sectionMeta")

        intel_layout.addWidget(intel_title)
        intel_layout.addWidget(intel_subtitle)
        intel_layout.addWidget(self.create_separator())

        risk_legend = QHBoxLayout()

        legend_label = QLabel("PREDICTED RISK")
        legend_label.setObjectName("sectionMeta")

        risk_legend.addWidget(legend_label)
        risk_legend.addStretch()

        self.road_count_label = QLabel("0 ROADS")
        self.road_count_label.setStyleSheet(
            f"color: {CYAN}; font-size: 9px; "
            "font-weight: bold;"
        )

        risk_legend.addWidget(self.road_count_label)
        intel_layout.addLayout(risk_legend)

        self.prediction_layout = QVBoxLayout()
        self.prediction_layout.setSpacing(8)

        intel_layout.addLayout(self.prediction_layout)
        intel_layout.addStretch()

        intel_layout.addWidget(self.create_separator())

        self.intel_summary = QLabel(
            "WAITING FOR AI PREDICTIONS"
        )
        self.intel_summary.setWordWrap(True)
        self.intel_summary.setStyleSheet(
            f"color: {MUTED}; font-size: 9px;"
        )

        intel_layout.addWidget(self.intel_summary)

        center.addWidget(intelligence, 3)
        root.addLayout(center, 5)

        # LOWER ANALYTICS

        lower = QHBoxLayout()
        lower.setSpacing(11)

        chart_panel = self.create_panel()
        chart_layout = QVBoxLayout(chart_panel)
        chart_layout.setContentsMargins(13, 12, 13, 10)
        chart_layout.setSpacing(7)

        chart_header = QHBoxLayout()

        chart_title = QLabel("RISK DISTRIBUTION")
        chart_title.setObjectName("sectionTitle")

        chart_meta = QLabel("PREDICTION VALUES")
        chart_meta.setObjectName("sectionMeta")

        chart_header.addWidget(chart_title)
        chart_header.addStretch()
        chart_header.addWidget(chart_meta)

        chart_layout.addLayout(chart_header)
        chart_layout.addWidget(self.create_separator())

        self.chart = RiskChart()
        chart_layout.addWidget(self.chart)

        lower.addWidget(chart_panel, 6)

        # ALERT CENTER

        alert_panel = self.create_panel()
        alert_layout = QVBoxLayout(alert_panel)
        alert_layout.setContentsMargins(13, 12, 13, 10)
        alert_layout.setSpacing(8)

        alert_header = QHBoxLayout()

        alert_title = QLabel("ALERT CENTER")
        alert_title.setObjectName("sectionTitle")

        alert_meta = QLabel("HIGH / CRITICAL ROADS")
        alert_meta.setObjectName("sectionMeta")

        alert_header.addWidget(alert_title)
        alert_header.addStretch()
        alert_header.addWidget(alert_meta)

        alert_layout.addLayout(alert_header)
        alert_layout.addWidget(self.create_separator())

        self.alerts_layout = QVBoxLayout()
        self.alerts_layout.setSpacing(7)

        alert_layout.addLayout(self.alerts_layout)
        alert_layout.addStretch()

        lower.addWidget(alert_panel, 4)
        root.addLayout(lower, 2)

        # DATA UPDATE FOOTER

        footer = self.create_panel()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(14, 10, 14, 10)

        footer_title = QLabel("AI DATA UPDATE")
        footer_title.setStyleSheet(
            f"color: {TEXT}; font-size: 10px; "
            "font-weight: bold;"
        )

        self.update_time_label = QLabel("Last update: Waiting")
        self.update_time_label.setStyleSheet(
            f"color: {CYAN}; font-size: 10px;"
        )

        footer_layout.addWidget(footer_title)
        footer_layout.addStretch()
        footer_layout.addWidget(self.update_time_label)

        root.addWidget(footer)

        disclaimer = QLabel(
            "Risk categories are based on the shared "
            "TrafficDataManager classification thresholds."
        )
        disclaimer.setStyleSheet(
            f"color: {MUTED}; font-size: 8px;"
        )

        root.addWidget(disclaimer)

        # DATA REFRESH

        self.load_data()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.load_data)
        self.timer.start(3000)

    # --------------------------------------------------
    # UI HELPERS
    # --------------------------------------------------

    def create_panel(self):
        panel = QFrame()
        panel.setObjectName("panel")
        return panel

    def create_separator(self):
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet(
            f"background: {BORDER}; border: none;"
        )
        return line

    def clear_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()

            if widget:
                widget.deleteLater()

    def risk_style(self, value):
        category = TrafficDataManager.classify_risk(value)

        styles = {
            TrafficDataManager.LOW: ("LOW", GREEN),
            TrafficDataManager.MEDIUM: ("MEDIUM", ORANGE),
            TrafficDataManager.HIGH: ("HIGH", "#fb923c"),
            TrafficDataManager.CRITICAL: ("CRITICAL", RED)
        }

        return styles[category]

    def set_data_status(self, message, color):
        self.feed_status.setText(f"●  {message}")
        self.feed_status.setStyleSheet(
            f"color: {color}; font-size: 9px; "
            "font-weight: bold;"
        )

        if color == GREEN:
            background = "#0b302d"
            border = "#175548"
        elif color == RED:
            background = "#351b27"
            border = "#713143"
        else:
            background = "#302719"
            border = "#76552a"

        self.system_status.setText(f"DATA STATUS  ●  {message}")
        self.system_status.setStyleSheet(f"""
            color: {color};
            background: {background};
            border: 1px solid {border};
            border-radius: 5px;
            padding: 8px 11px;
            font-size: 9px;
            font-weight: bold;
        """)

    # --------------------------------------------------
    # LOAD AI PREDICTIONS
    # --------------------------------------------------

    def load_data(self):
        try:
            new_predictions = TrafficDataManager.load_predictions(
                require_all=True
            )

            summary = TrafficDataManager.get_summary(
                new_predictions
            )

        except TrafficDataError as error:
            self.predictions = {}
            self.data_valid = False

            self.road_metric.value_label.setText("0")
            self.average_metric.value_label.setText("—")
            self.critical_metric.value_label.setText("0")
            self.road_count_label.setText("0 ROADS")

            self.traffic_map.predictions = {}
            self.traffic_map.update()

            self.chart.set_data({})
            self.update_predictions()
            self.update_alerts()

            self.update_time_label.setText("Last update: Invalid data")
            self.set_data_status("INVALID AI DATA", RED)

            self.intel_summary.setText(str(error))
            return

        self.predictions = new_predictions
        self.data_valid = True

        total = summary["road_count"]
        average = summary["average_risk"]
        critical = summary["critical_count"]

        self.road_metric.value_label.setText(str(total))
        self.average_metric.value_label.setText(
            f"{average:.1f}%"
        )
        self.critical_metric.value_label.setText(str(critical))

        self.road_count_label.setText(f"{total} ROADS")

        self.traffic_map.predictions = new_predictions
        self.traffic_map.update()

        self.chart.set_data(new_predictions)

        self.update_predictions()
        self.update_alerts()

        prediction_path = os.path.join(
            os.path.dirname(
                os.path.dirname(os.path.abspath(__file__))
            ),
            "data",
            "ai_prediction.txt"
        )

        try:
            timestamp = os.path.getmtime(prediction_path)
            self.last_update = datetime.fromtimestamp(timestamp)

            self.update_time_label.setText(
                "Last update: " +
                self.last_update.strftime("%d.%m.%Y %H:%M:%S")
            )
        except OSError:
            self.update_time_label.setText(
                "Last update: Timestamp unavailable"
            )

        self.set_data_status("AI DATA VALID", GREEN)

    # --------------------------------------------------
    # AI RISK MONITOR
    # --------------------------------------------------

    def update_predictions(self):
        self.clear_layout(self.prediction_layout)

        if not self.predictions:
            message = QLabel(
                "No valid prediction data found.\n\n"
                "Run the AI engine to populate the traffic risk feed."
            )
            message.setWordWrap(True)
            message.setStyleSheet(
                f"color: {MUTED}; font-size: 10px;"
            )
            self.prediction_layout.addWidget(message)

            self.intel_summary.setText(
                "AI prediction feed is currently unavailable."
            )
            return

        ranked = sorted(
            self.predictions.items(),
            key=lambda item: item[1],
            reverse=True
        )

        for road, value in ranked:
            risk, accent = self.risk_style(value)

            row = QFrame()
            row.setStyleSheet(f"""
                QFrame {{
                    background: {PANEL_ALT};
                    border: 1px solid {BORDER};
                    border-left: 3px solid {accent};
                    border-radius: 5px;
                }}
            """)

            row_layout = QVBoxLayout(row)
            row_layout.setContentsMargins(9, 7, 9, 7)
            row_layout.setSpacing(5)

            top = QHBoxLayout()

            road_name = QLabel(f"ROAD {road}")
            road_name.setStyleSheet(
                f"color: {TEXT}; font-size: 10px; "
                "font-weight: bold;"
            )

            value_label = QLabel(f"{value:.1f}%")
            value_label.setStyleSheet(
                f"color: {accent}; font-size: 12px; "
                "font-weight: bold;"
            )

            top.addWidget(road_name)
            top.addStretch()
            top.addWidget(value_label)

            progress = QProgressBar()
            progress.setRange(0, 100)
            progress.setValue(round(value))
            progress.setTextVisible(False)
            progress.setFixedHeight(5)
            progress.setStyleSheet(f"""
                QProgressBar {{
                    background: #20364c;
                    border: none;
                    border-radius: 2px;
                }}
                QProgressBar::chunk {{
                    background: {accent};
                    border-radius: 2px;
                }}
            """)

            bottom = QLabel(risk)
            bottom.setStyleSheet(
                f"color: {accent}; font-size: 8px; "
                "font-weight: bold; letter-spacing: 1px;"
            )

            row_layout.addLayout(top)
            row_layout.addWidget(progress)
            row_layout.addWidget(bottom)

            self.prediction_layout.addWidget(row)

        highest_road, highest_value = ranked[0]
        highest_level, _ = self.risk_style(highest_value)

        self.intel_summary.setText(
            f"HIGHEST RISK: ROAD {highest_road}  |  "
            f"{highest_value:.1f}%  |  {highest_level}"
        )

    # --------------------------------------------------
    # ALERT CENTER
    # --------------------------------------------------

    def update_alerts(self):
        self.clear_layout(self.alerts_layout)

        if not self.predictions:
            message = QLabel(
                "Alerts unavailable: prediction data is invalid."
            )
            message.setStyleSheet(
                f"color: {MUTED}; font-size: 9px;"
            )
            self.alerts_layout.addWidget(message)
            return

        ranked = sorted(
            self.predictions.items(),
            key=lambda item: item[1],
            reverse=True
        )

        alerts = [
            (road, value)
            for road, value in ranked
            if TrafficDataManager.classify_risk(value)
            in (
                TrafficDataManager.HIGH,
                TrafficDataManager.CRITICAL
            )
        ][:3]

        if not alerts:
            message = QLabel(
                "✓  No high-risk roads detected."
            )
            message.setStyleSheet(
                f"color: {GREEN}; font-size: 10px;"
            )
            self.alerts_layout.addWidget(message)
            return

        for road, value in alerts:
            category = TrafficDataManager.classify_risk(value)

            if category == TrafficDataManager.CRITICAL:
                accent = RED
                level = "CRITICAL"
                description = "Immediate attention recommended"
            else:
                accent = "#fb923c"
                level = "HIGH"
                description = "Elevated traffic risk predicted"

            alert = QFrame()
            alert.setStyleSheet(f"""
                QFrame {{
                    background: {PANEL_ALT};
                    border: 1px solid {BORDER};
                    border-left: 3px solid {accent};
                    border-radius: 5px;
                }}
            """)

            alert_layout = QVBoxLayout(alert)
            alert_layout.setContentsMargins(9, 7, 9, 7)
            alert_layout.setSpacing(3)

            heading = QLabel(
                f"{level}  /  ROAD {road}"
            )
            heading.setStyleSheet(
                f"color: {accent}; font-size: 9px; "
                "font-weight: bold;"
            )

            detail = QLabel(f"Predicted risk: {value:.1f}%")
            detail.setStyleSheet(
                f"color: {TEXT}; font-size: 9px;"
            )

            note = QLabel(description)
            note.setStyleSheet(
                f"color: {MUTED}; font-size: 8px;"
            )

            alert_layout.addWidget(heading)
            alert_layout.addWidget(detail)
            alert_layout.addWidget(note)

            self.alerts_layout.addWidget(alert)
