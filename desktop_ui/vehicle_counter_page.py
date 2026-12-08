
import os
import json
import time
from datetime import datetime

import cv2
from ultralytics import YOLO

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QImage, QPixmap
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QFrame, QMessageBox, QComboBox
)


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_FILE = os.path.join(BASE_DIR, "data", "vehicle_count.json")

MODEL_FILE = "yolov8n.pt"

VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}


class VehicleCounterWorker(QThread):

    frame_ready = Signal(QImage)
    counts_ready = Signal(dict)
    status_changed = Signal(str)
    error_occurred = Signal(str)

    def __init__(self, source, road, confidence=0.35):
        super().__init__()

        self.source = source
        self.road = road
        self.confidence = confidence

        self.running = True

        self.counted_ids = set()
        self.previous_positions = {}

        self.counts = {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        }

        self.last_save_time = 0

    def stop(self):
        self.running = False

    def save_counts(self):
        os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)

        data = {
            "road": self.road,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "source": str(self.source),
            "method": "YOLOv8 + ByteTrack line crossing",
            "total_counted": sum(self.counts.values()),
            "vehicle_counts": self.counts.copy()
        }

        temporary_file = OUTPUT_FILE + ".tmp"

        with open(temporary_file, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                ensure_ascii=False,
                indent=4
            )

        os.replace(temporary_file, OUTPUT_FILE)
        self.last_save_time = time.monotonic()

    def prepare_camera_source(self):
        camera_source = self.source

        if (
            isinstance(camera_source, str)
            and camera_source.isdigit()
        ):
            camera_source = int(camera_source)

        return camera_source

    def open_capture(self, camera_source):
        capture = cv2.VideoCapture(camera_source)

        if not capture.isOpened():
            capture.release()

            raise RuntimeError(
                "Camera or video could not be opened. "
                "Check the source and camera permissions."
            )

        return capture

    def initialize_detection(self):
        self.status_changed.emit("Loading YOLO model...")

        model = YOLO(MODEL_FILE)

        camera_source = self.prepare_camera_source()
        capture = self.open_capture(camera_source)

        # Başlangıçta sıfır sayımını da kaydet.
        self.save_counts()
        self.counts_ready.emit(self.counts.copy())

        self.status_changed.emit(
            f"YOLO RUNNING | ROAD {self.road}"
        )

        return model, capture, camera_source

    def get_tracking_results(self, model, frame):
        return model.track(
            frame,
            persist=True,
            tracker="bytetrack.yaml",
            conf=self.confidence,
            classes=[2, 3, 5, 7],
            verbose=False
        )

    def count_vehicle(self, track_id, class_name, previous_y, center_y, line_y):
        crossed_line = (
            previous_y is not None
            and previous_y < line_y <= center_y
            and track_id not in self.counted_ids
        )

        if not crossed_line:
            return

        self.counted_ids.add(track_id)
        self.counts[class_name] += 1

        self.save_counts()
        self.counts_ready.emit(self.counts.copy())

    def draw_vehicle(self, annotated, class_name, track_id, coordinates):
        x1, y1, x2, y2 = map(int, coordinates)

        cv2.rectangle(
            annotated,
            (x1, y1),
            (x2, y2),
            (40, 210, 150),
            2
        )

        label = f"{class_name} | ID {track_id}"

        cv2.putText(
            annotated,
            label,
            (x1, max(25, y1 - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (40, 210, 150),
            2
        )

    def process_tracked_vehicles(self, annotated, results, line_y):
        if not results or results[0].boxes is None:
            return

        boxes = results[0].boxes
        ids = boxes.id

        if ids is None:
            return

        track_ids = ids.int().cpu().tolist()
        class_ids = boxes.cls.int().cpu().tolist()
        coordinates = boxes.xyxy.cpu().tolist()

        for track_id, class_id, box in zip(
            track_ids,
            class_ids,
            coordinates
        ):
            self.process_single_vehicle(
                annotated,
                track_id,
                class_id,
                box,
                line_y
            )

    def process_single_vehicle(
        self,
        annotated,
        track_id,
        class_id,
        box,
        line_y
    ):
        x1, y1, x2, y2 = map(int, box)
        center_y = (y1 + y2) // 2

        class_name = VEHICLE_CLASSES.get(class_id)

        if class_name is None:
            return

        previous_y = self.previous_positions.get(track_id)

        # Araç çizgiyi yukarıdan aşağıya geçerse say.
        self.count_vehicle(
            track_id,
            class_name,
            previous_y,
            center_y,
            line_y
        )

        self.previous_positions[track_id] = center_y

        self.draw_vehicle(
            annotated,
            class_name,
            track_id,
            (x1, y1, x2, y2)
        )

    def draw_frame_information(self, annotated):
        total = sum(self.counts.values())

        cv2.putText(
            annotated,
            f"ROAD: {self.road} | COUNTED: {total}",
            (18, 35),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 255, 255),
            2
        )

    def convert_frame_to_image(self, annotated):
        rgb = cv2.cvtColor(
            annotated,
            cv2.COLOR_BGR2RGB
        )

        return QImage(
            rgb.data,
            rgb.shape[1],
            rgb.shape[0],
            rgb.strides[0],
            QImage.Format.Format_RGB888
        ).copy()

    def process_frame(self, model, frame):
        height, width = frame.shape[:2]
        line_y = int(height * 0.60)

        results = self.get_tracking_results(model, frame)

        annotated = frame.copy()

        cv2.line(
            annotated,
            (0, line_y),
            (width, line_y),
            (255, 190, 40),
            3
        )

        self.process_tracked_vehicles(
            annotated,
            results,
            line_y
        )

        self.draw_frame_information(annotated)

        image = self.convert_frame_to_image(annotated)

        self.frame_ready.emit(image)

    def handle_unavailable_frame(self, camera_source):
        if isinstance(camera_source, str):
            self.status_changed.emit(
                "Video playback completed"
            )
        else:
            self.status_changed.emit(
                "Camera frame unavailable"
            )

    def save_periodic_counts(self):
        # Yeni araç geçmese de kayıt zamanını güncelle.
        if time.monotonic() - self.last_save_time >= 10:
            self.save_counts()

    def process_video_stream(self, model, capture, camera_source):
        while self.running:
            success, frame = capture.read()

            if not success:
                self.handle_unavailable_frame(camera_source)
                break

            self.process_frame(model, frame)
            self.save_periodic_counts()

            self.msleep(20)

    def run(self):
        capture = None

        try:
            model, capture, camera_source = self.initialize_detection()

            self.process_video_stream(
                model,
                capture,
                camera_source
            )

            self.save_counts()
            self.counts_ready.emit(self.counts.copy())

        except Exception as error:
            self.error_occurred.emit(str(error))

        finally:
            self.release_capture(capture)
            self.status_changed.emit("Detection stopped")

    @staticmethod
    def release_capture(capture):
        if capture is not None:
            capture.release()


class VehicleCounterPage(QWidget):

    def __init__(self):
        super().__init__()

        self.worker = None
        self.selected_video = None

        self.setStyleSheet("""
            QWidget {
                background: #07111f;
                color: #e8f4ff;
                font-family: Segoe UI;
            }

            QFrame#Panel {
                background: #0d1b2c;
                border: 1px solid #1b344d;
                border-radius: 12px;
            }

            QLabel#Heading {
                color: #32c5f4;
                font-size: 23px;
                font-weight: bold;
            }

            QLabel#Muted {
                color: #8da8c2;
                font-size: 11px;
            }

            QLabel#MetricValue {
                color: #32c5f4;
                font-size: 27px;
                font-weight: bold;
            }

            QPushButton {
                background: #123653;
                color: #e8f4ff;
                border: 1px solid #245475;
                border-radius: 8px;
                padding: 11px 16px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #185078;
            }

            QPushButton:disabled {
                background: #172638;
                color: #64748b;
                border-color: #26394d;
            }

            QComboBox {
                background: #102239;
                color: #e8f4ff;
                border: 1px solid #245475;
                border-radius: 7px;
                padding: 9px;
                min-width: 100px;
            }

            QComboBox QAbstractItemView {
                background: #102239;
                color: #e8f4ff;
                selection-background-color: #185078;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 22, 24, 22)
        root.setSpacing(15)

        heading = QLabel("VEHICLE COUNTING CENTER")
        heading.setObjectName("Heading")
        root.addWidget(heading)

        subtitle = QLabel(
            "YOLOv8 AI VEHICLE DETECTION | CAMERA & VIDEO ANALYSIS"
        )
        subtitle.setObjectName("Muted")
        root.addWidget(subtitle)

        # ROAD SELECTION
        road_row = QHBoxLayout()

        road_label = QLabel("TARGET ROAD SEGMENT:")
        road_label.setStyleSheet(
            "color: #8da8c2; font-weight: bold;"
        )

        self.road_combo = QComboBox()
        self.road_combo.addItems([
            "R1", "R2", "R3", "R4", "R5", "R6", "R7"
        ])

        road_row.addWidget(road_label)
        road_row.addWidget(self.road_combo)
        road_row.addStretch()

        root.addLayout(road_row)

        # CONTROL BUTTONS
        controls = QHBoxLayout()

        self.camera_button = QPushButton("START CAMERA")
        self.video_button = QPushButton("SELECT VIDEO")
        self.stop_button = QPushButton("STOP DETECTION")

        self.stop_button.setEnabled(False)

        self.camera_button.clicked.connect(self.start_camera)
        self.video_button.clicked.connect(self.select_video)
        self.stop_button.clicked.connect(self.stop_detection)

        controls.addWidget(self.camera_button)
        controls.addWidget(self.video_button)
        controls.addWidget(self.stop_button)
        controls.addStretch()

        root.addLayout(controls)

        self.status_label = QLabel(
            "SYSTEM READY | Select a road and camera or video"
        )
        self.status_label.setObjectName("Muted")

        root.addWidget(self.status_label)

        # MAIN CONTENT
        content = QHBoxLayout()
        content.setSpacing(15)

        preview_panel = QFrame()
        preview_panel.setObjectName("Panel")

        preview_layout = QVBoxLayout(preview_panel)
        preview_layout.setContentsMargins(12, 12, 12, 12)

        preview_title = QLabel("LIVE DETECTION VIEW")
        preview_title.setStyleSheet(
            "color: #32c5f4; font-weight: bold; padding: 5px;"
        )

        preview_layout.addWidget(preview_title)

        self.preview = QLabel("CAMERA / VIDEO PREVIEW")
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(600, 400)

        self.preview.setStyleSheet("""
            background: #050c15;
            color: #64748b;
            border: 1px dashed #29445f;
            border-radius: 8px;
            font-size: 15px;
        """)

        preview_layout.addWidget(self.preview, 1)

        content.addWidget(preview_panel, 3)

        metrics_panel = QFrame()
        metrics_panel.setObjectName("Panel")

        metrics_layout = QVBoxLayout(metrics_panel)
        metrics_layout.setContentsMargins(16, 16, 16, 16)
        metrics_layout.setSpacing(12)

        metrics_title = QLabel("DETECTED VEHICLES")
        metrics_title.setStyleSheet(
            "color: #32c5f4; font-weight: bold;"
        )

        metrics_layout.addWidget(metrics_title)

        self.total_value = self.create_metric(
            metrics_layout, "TOTAL COUNTED"
        )

        self.car_value = self.create_metric(
            metrics_layout, "CARS"
        )

        self.motorcycle_value = self.create_metric(
            metrics_layout, "MOTORCYCLES"
        )

        self.bus_value = self.create_metric(
            metrics_layout, "BUSES"
        )

        self.truck_value = self.create_metric(
            metrics_layout, "TRUCKS"
        )

        metrics_layout.addStretch()

        self.save_label = QLabel(
            "OUTPUT: data/vehicle_count.json"
        )
        self.save_label.setObjectName("Muted")
        self.save_label.setWordWrap(True)

        metrics_layout.addWidget(self.save_label)

        content.addWidget(metrics_panel, 1)

        root.addLayout(content, 1)

        note = QLabel(
            "COUNTING METHOD: A tracked vehicle is counted once "
            "when it crosses the virtual line. The selected road "
            "segment is saved with the count."
        )

        note.setObjectName("Muted")
        note.setWordWrap(True)

        root.addWidget(note)

    def create_metric(self, layout, label_text):
        label = QLabel(label_text)
        label.setObjectName("Muted")

        layout.addWidget(label)

        value = QLabel("0")
        value.setObjectName("MetricValue")

        layout.addWidget(value)

        return value

    def start_camera(self):
        self.start_detection("0")

    def select_video(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Traffic Video",
            "",
            "Video Files (*.mp4 *.avi *.mov *.mkv *.webm);;All Files (*)"
        )

        if path:
            self.selected_video = path
            self.start_detection(path)

    def start_detection(self, source):
        if self.worker is not None and self.worker.isRunning():
            QMessageBox.warning(
                self,
                "Detection Running",
                "Stop the current detection before starting another source."
            )

            return

        selected_road = self.road_combo.currentText()

        self.reset_metrics()

        self.preview.setText(
            f"Loading model...\nSelected road: {selected_road}"
        )

        self.status_label.setText(
            f"INITIALIZING YOLOv8 | ROAD {selected_road}"
        )

        self.worker = VehicleCounterWorker(
            source=source,
            road=selected_road
        )

        self.worker.frame_ready.connect(self.update_frame)
        self.worker.counts_ready.connect(self.update_counts)
        self.worker.status_changed.connect(self.update_status)
        self.worker.error_occurred.connect(self.show_error)
        self.worker.finished.connect(self.detection_finished)

        self.camera_button.setEnabled(False)
        self.video_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.road_combo.setEnabled(False)

        self.worker.start()

    def update_frame(self, image):
        pixmap = QPixmap.fromImage(image)

        self.preview.setPixmap(
            pixmap.scaled(
                self.preview.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
        )

    def update_counts(self, counts):
        self.car_value.setText(str(counts.get("Car", 0)))

        self.motorcycle_value.setText(
            str(counts.get("Motorcycle", 0))
        )

        self.bus_value.setText(str(counts.get("Bus", 0)))

        self.truck_value.setText(str(counts.get("Truck", 0)))

        self.total_value.setText(
            str(sum(counts.values()))
        )

    def update_status(self, message):
        self.status_label.setText(message.upper())

    def show_error(self, message):
        self.status_label.setText("DETECTION ERROR")

        QMessageBox.critical(
            self,
            "Vehicle Detection Error",
            message
        )

    def detection_finished(self):
        self.camera_button.setEnabled(True)
        self.video_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.road_combo.setEnabled(True)

    def stop_detection(self):
        if self.worker is not None and self.worker.isRunning():
            self.status_label.setText("STOPPING DETECTION...")

            self.worker.stop()
            self.worker.wait(5000)

        self.detection_finished()

    def reset_metrics(self):
        for value in (
            self.total_value,
            self.car_value,
            self.motorcycle_value,
            self.bus_value,
            self.truck_value
        ):
            value.setText("0")

    def closeEvent(self, event):
        self.stop_detection()
        event.accept()
