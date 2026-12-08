
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget,
    QHBoxLayout, QStackedWidget
)
from PySide6.QtCore import QProcess, QTimer

from sidebar import Sidebar
from dashboard import Dashboard
from pages import create_pages
from traffic_map import TrafficMapWidget
from ai_panel import AIPredictions
from route_panel import RoutePanel
from system_monitor import SystemMonitor
from analytics_panel import AnalyticsPanel
from decision_panel import DecisionPanel
from event_history import EventHistory
from traffic_sorting_page import TrafficSortingPage
from assembly_panel import AssemblyPanel
from route_history_page import RouteHistoryPage
from vehicle_counter_page import VehicleCounterPage


BASE_DIR = Path(__file__).resolve().parent.parent
AI_DIR = BASE_DIR / "ai_engine"


class SmartFlowWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle(
            "SMARTFLOW AI | Intelligent Traffic Management"
        )
        self.setMinimumSize(1350, 850)

        self.feed_process = None
        self.ai_process = None
        self.first_feed_completed = False

        self.feed_timer = QTimer(self)
        self.feed_timer.setInterval(60000)
        self.feed_timer.timeout.connect(self.start_live_feed)

        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.pages = QStackedWidget()
        original_pages = create_pages()

        self.dashboard = Dashboard()
        self.traffic_map = TrafficMapWidget()

        map_page = QWidget()
        map_layout = QHBoxLayout(map_page)
        map_layout.setContentsMargins(20, 20, 20, 20)
        map_layout.addWidget(self.traffic_map)

        self.ai_panel = AIPredictions()
        self.route_panel = RoutePanel()

        self.route_panel.route_calculated.connect(
            self.traffic_map.set_route
        )
        self.route_panel.route_calculated.connect(
            self.dashboard.traffic_map.set_route
        )

        simulation_page = original_pages[4]
        performance_page = original_pages[5]
        architecture_page = original_pages[6]

        system_monitor_page = SystemMonitor()
        analytics_page = AnalyticsPanel()
        decision_page = DecisionPanel()
        event_history_page = EventHistory()
        sorting_page = TrafficSortingPage()

        self.assembly_panel = AssemblyPanel()
        route_history_page = RouteHistoryPage()
        self.vehicle_counter_page = VehicleCounterPage()

        self.page_widgets = [
            self.dashboard,
            map_page,
            self.ai_panel,
            self.route_panel,
            simulation_page,
            performance_page,
            architecture_page,
            system_monitor_page,
            analytics_page,
            decision_page,
            event_history_page,
            sorting_page,
            self.assembly_panel,
            route_history_page,
            self.vehicle_counter_page
        ]

        for page in self.page_widgets:
            self.pages.addWidget(page)

        self.sidebar = Sidebar(self.change_page)

        main_layout.addWidget(self.sidebar)
        main_layout.addWidget(self.pages, 1)

        self.change_page(0)

        # Canli sistem otomatik baslatilir.
        QTimer.singleShot(1500, self.start_live_feed)

    def change_page(self, index):
        if 0 <= index < self.pages.count():
            self.pages.setCurrentIndex(index)

    def print_output(self, process, label):
        output = bytes(process.readAllStandardOutput())

        if output:
            print(
                output.decode("utf-8", errors="replace"),
                end="",
                flush=True
            )

        errors = bytes(process.readAllStandardError())

        if errors:
            print(
                f"\n[{label} HATA]\n"
                + errors.decode("utf-8", errors="replace"),
                end="",
                flush=True
            )

    def start_live_feed(self):
        if self.feed_process is not None:
            if self.feed_process.state() != QProcess.NotRunning:
                return

        print("\n[SMARTFLOW] TomTom canli veri servisi baslatiliyor...")

        self.feed_process = QProcess(self)
        self.feed_process.setWorkingDirectory(str(BASE_DIR))

        self.feed_process.readyReadStandardOutput.connect(
            lambda: self.print_output(
                self.feed_process, "TOMTOM"
            )
        )

        self.feed_process.readyReadStandardError.connect(
            lambda: self.print_output(
                self.feed_process, "TOMTOM"
            )
        )

        self.feed_process.finished.connect(
            self.on_feed_finished
        )

        self.feed_process.start(
            sys.executable,
            [
                str(AI_DIR / "live_traffic_feed.py"),
                "--once"
            ]
        )

    def on_feed_finished(self, exit_code, exit_status):
        if self.feed_process is not None:
            self.print_output(self.feed_process, "TOMTOM")

        print(
            f"\n[SMARTFLOW] TomTom veri islemi tamamlandi. "
            f"Cikis kodu: {exit_code}",
            flush=True
        )

        if not self.first_feed_completed:
            self.first_feed_completed = True
            self.start_live_ai()
            self.feed_timer.start()

    def start_live_ai(self):
        if self.ai_process is not None:
            if self.ai_process.state() != QProcess.NotRunning:
                return

        print(
            "\n[SMARTFLOW] AI ve Sensor Fusion servisi baslatiliyor...",
            flush=True
        )

        self.ai_process = QProcess(self)
        self.ai_process.setWorkingDirectory(str(BASE_DIR))

        self.ai_process.readyReadStandardOutput.connect(
            lambda: self.print_output(
                self.ai_process, "AI"
            )
        )

        self.ai_process.readyReadStandardError.connect(
            lambda: self.print_output(
                self.ai_process, "AI"
            )
        )

        self.ai_process.finished.connect(
            self.on_ai_finished
        )

        self.ai_process.start(
            sys.executable,
            [
                str(AI_DIR / "live_prediction.py"),
                "--watch"
            ]
        )

    def on_ai_finished(self, exit_code, exit_status):
        if self.ai_process is not None:
            self.print_output(self.ai_process, "AI")

        print(
            f"\n[SMARTFLOW] AI servisi durdu. "
            f"Cikis kodu: {exit_code}",
            flush=True
        )

    def closeEvent(self, event):
        print("\n[SMARTFLOW] Sistem kapatiliyor...", flush=True)

        self.feed_timer.stop()

        if hasattr(self, "vehicle_counter_page"):
            self.vehicle_counter_page.stop_detection()

        for process in (self.feed_process, self.ai_process):
            if (
                process is not None
                and process.state() != QProcess.NotRunning
            ):
                process.terminate()

                if not process.waitForFinished(2000):
                    process.kill()
                    process.waitForFinished(1000)

        event.accept()


if __name__ == "__main__":
    print("=" * 65)
    print("SMARTFLOW AI | INTELLIGENT TRAFFIC MANAGEMENT")
    print("BASLATMA SISTEMI")
    print("=" * 65)
    print("[SMARTFLOW] Ana arayuz hazirlaniyor...", flush=True)

    app = QApplication(sys.argv)

    window = SmartFlowWindow()
    window.show()

    print("[SMARTFLOW] Ana arayuz acildi.", flush=True)
    print("[SMARTFLOW] Canli servisler otomatik baslatilacak.", flush=True)

    sys.exit(app.exec())
