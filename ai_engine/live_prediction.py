
import argparse
import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import cv2
from ultralytics import YOLO


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_FILE = DATA_DIR / "vehicle_count.json"
MODEL_FILE = BASE_DIR / "yolov8n.pt"

DATA_DIR.mkdir(parents=True, exist_ok=True)

VEHICLE_CLASSES = {
    2: "Car",
    3: "Motorcycle",
    5: "Bus",
    7: "Truck"
}

CAMERA_RETRY_LIMIT = 10
CAMERA_RETRY_DELAY = 0.5
CAMERA_BACKENDS = [
    cv2.CAP_DSHOW,
    cv2.CAP_MSMF,
    cv2.CAP_ANY
]


@dataclass
class FrameContext:
    road: str
    confidence: float
    line_position: float
    previous_sides: dict
    last_seen: dict
    counted_ids: set
    counts: dict
    total_counted: int
    save_every: int
    source: object
    source_type: str
    started_at: float


def now_text():
    return datetime.now(timezone.utc).isoformat()


def atomic_save(data):
    temp_file = OUTPUT_FILE.with_name(
        f"vehicle_count_{os.getpid()}_{time.time_ns()}.tmp"
    )

    try:
        temp_file.write_text(
            json.dumps(data, ensure_ascii=False, indent=4),
            encoding="utf-8"
        )

        for _ in range(10):
            try:
                os.replace(temp_file, OUTPUT_FILE)
                return True
            except PermissionError:
                time.sleep(0.2)

        print("[UYARI] JSON dosyasi kilitli. Kayit yapilamadi.", flush=True)
        return False

    except OSError as error:
        print(f"[KAYIT HATASI] {error}", flush=True)
        return False

    finally:
        try:
            if temp_file.exists():
                temp_file.unlink()
        except OSError:
            pass


def save_status(
    road, counts, source_type, source_path,
    total_counted, started_at, frame_count,
    status="ACTIVE"
):
    elapsed = max(1, int(time.time() - started_at))

    data = {
        "road": road,
        "timestamp": now_text(),
        "source": source_type,
        "source_path": str(source_path),
        "method": "YOLOv8 + ByteTrack",
        "measurement_type": "LINE_CROSSING_COUNT",
        "total_counted": int(total_counted),
        "vehicle_counts": dict(counts),
        "elapsed_seconds": elapsed,
        "vehicles_per_minute": round(
            total_counted / (elapsed / 60), 2
        ),
        "frame_count": int(frame_count),
        "status": status
    }

    atomic_save(data)
    return data


def resolve_source(source):
    source = str(source)

    if source.isdigit():
        return int(source)

    path = Path(source)
    candidates = [path, BASE_DIR / path]

    for candidate in candidates:
        if candidate.exists():
            return str(candidate.resolve())

    raise FileNotFoundError(f"Video bulunamadi: {source}")


def open_camera(source):
    """Windows kamerasi icin farkli OpenCV backend'lerini dener."""

    if not isinstance(source, int):
        cap = cv2.VideoCapture(source)
        if cap.isOpened():
            return cap
        cap.release()
        raise RuntimeError(f"Video acilamadi: {source}")

    for backend in CAMERA_BACKENDS:
        cap = cv2.VideoCapture(source, backend)

        if cap.isOpened():
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

            for _ in range(5):
                success, frame = cap.read()
                if success and frame is not None and frame.size:
                    print(
                        f"[OK] Kamera backend: {backend}",
                        flush=True
                    )
                    return cap
                time.sleep(0.2)

        cap.release()

    raise RuntimeError(
        "Kamera acilamadi. Kamera baska bir uygulama tarafindan "
        "kullaniliyor olabilir."
    )


def handle_failed_frame(
    cap, source, source_type, consecutive_failures
):
    if source_type == "RECORDED_VIDEO":
        print("[INFO] Video sona erdi.", flush=True)
        return cap, consecutive_failures, True, "STOPPED"

    consecutive_failures += 1

    print(
        f"[KAMERA UYARISI] Kare okunamadi "
        f"({consecutive_failures}/{CAMERA_RETRY_LIMIT})",
        flush=True
    )

    if consecutive_failures < CAMERA_RETRY_LIMIT:
        time.sleep(CAMERA_RETRY_DELAY)
        return cap, consecutive_failures, False, "ERROR"

    print("[INFO] Kamera yeniden baglaniyor...", flush=True)

    cap.release()
    time.sleep(1)

    try:
        cap = open_camera(source)
        consecutive_failures = 0
        print("[OK] Kamera yeniden baglandi.", flush=True)
        return cap, consecutive_failures, False, "ERROR"

    except Exception as error:
        print(
            f"[KAMERA HATASI] {error}",
            flush=True
        )
        return cap, consecutive_failures, True, "ERROR"


def update_vehicle_count(
    track_id,
    class_id,
    current_side,
    previous_sides,
    counted_ids,
    counts,
    total_counted
):
    previous_side = previous_sides.get(track_id)

    crossed = (
        current_side != 0
        and previous_side is not None
        and current_side != previous_side
    )

    if crossed and track_id not in counted_ids:
        counted_ids.add(track_id)

        vehicle_name = VEHICLE_CLASSES[class_id]
        counts[vehicle_name] += 1
        total_counted += 1

        print(
            f"[COUNT] {vehicle_name} | "
            f"ID:{track_id} | TOTAL:{total_counted}",
            flush=True
        )

    if current_side != 0:
        previous_sides[track_id] = current_side

    return total_counted


def draw_vehicle_detection(
    display, track_id, class_id, box, score
):
    x1, y1, x2, y2 = map(int, box)

    cv2.rectangle(
        display,
        (x1, y1),
        (x2, y2),
        (0, 255, 0),
        2
    )

    label = (
        f"{VEHICLE_CLASSES[class_id]} "
        f"ID:{track_id} {score:.2f}"
    )

    cv2.putText(
        display,
        label,
        (x1, max(20, y1 - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (0, 255, 0),
        2
    )


def process_detections(
    results,
    display,
    line_y,
    margin,
    frame_count,
    previous_sides,
    last_seen,
    counted_ids,
    counts,
    total_counted
):
    detection_count = 0

    if not results or results[0].boxes is None:
        return detection_count, total_counted

    boxes = results[0].boxes

    if boxes.id is None:
        return detection_count, total_counted

    track_ids = boxes.id.int().cpu().tolist()
    class_ids = boxes.cls.int().cpu().tolist()
    coordinates = boxes.xyxy.cpu().tolist()
    confidences = boxes.conf.cpu().tolist()

    for track_id, class_id, box, score in zip(
        track_ids,
        class_ids,
        coordinates,
        confidences
    ):
        if class_id not in VEHICLE_CLASSES:
            continue

        detection_count += 1

        _, y1, _, y2 = map(int, box)
        center_y = (y1 + y2) // 2

        if center_y < line_y - margin:
            current_side = -1
        elif center_y > line_y + margin:
            current_side = 1
        else:
            current_side = 0

        total_counted = update_vehicle_count(
            track_id,
            class_id,
            current_side,
            previous_sides,
            counted_ids,
            counts,
            total_counted
        )

        last_seen[track_id] = frame_count

        draw_vehicle_detection(
            display,
            track_id,
            class_id,
            box,
            score
        )

    return detection_count, total_counted


def remove_stale_tracks(frame_count, last_seen, previous_sides):
    stale_ids = [
        track_id
        for track_id, last_frame in last_seen.items()
        if frame_count - last_frame > 90
    ]

    for track_id in stale_ids:
        last_seen.pop(track_id, None)
        previous_sides.pop(track_id, None)


def draw_counting_line(display, width, line_y):
    cv2.line(
        display,
        (0, line_y),
        (width, line_y),
        (0, 255, 255),
        3
    )

    cv2.putText(
        display,
        "COUNTING LINE",
        (15, max(20, line_y - 12)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.55,
        (0, 255, 255),
        2
    )


def draw_frame_information(
    display, road, total_counted, detection_count
):
    cv2.putText(
        display,
        f"ROAD: {road} | TOTAL: {total_counted}",
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 255, 255),
        2
    )

    cv2.putText(
        display,
        f"DETECTED: {detection_count}",
        (15, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.65,
        (0, 255, 0),
        2
    )


def process_frame(frame, model, frame_count, context):
    height, width = frame.shape[:2]
    line_y = int(height * context.line_position)
    margin = max(5, int(height * 0.015))

    results = model.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        classes=list(VEHICLE_CLASSES.keys()),
        conf=context.confidence,
        iou=0.50,
        verbose=False
    )

    display = frame.copy()
    draw_counting_line(display, width, line_y)

    detection_count, context.total_counted = process_detections(
        results,
        display,
        line_y,
        margin,
        frame_count,
        context.previous_sides,
        context.last_seen,
        context.counted_ids,
        context.counts,
        context.total_counted
    )

    remove_stale_tracks(
        frame_count,
        context.last_seen,
        context.previous_sides
    )

    draw_frame_information(
        display,
        context.road,
        context.total_counted,
        detection_count
    )

    cv2.imshow("SMARTFLOW AI - YOLO VEHICLE COUNTER", display)

    if frame_count % context.save_every == 0:
        save_status(
            context.road,
            context.counts,
            context.source_type,
            context.source,
            context.total_counted,
            context.started_at,
            frame_count,
            "ACTIVE"
        )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        print(
            "[INFO] Sayim kullanici tarafindan durduruldu.",
            flush=True
        )
        return True

    return False


def print_results(counts, total_counted, frame_count, final_status):
    print("\n======================================", flush=True)
    print("SAYIM SONUCU", flush=True)
    print("======================================", flush=True)

    for vehicle, count in counts.items():
        print(f"{vehicle:12}: {count}", flush=True)

    print("TOPLAM:", total_counted, flush=True)
    print("KARE:", frame_count, flush=True)
    print("DURUM:", final_status, flush=True)
    print("KAYIT:", OUTPUT_FILE, flush=True)


def run_vehicle_counter(
    source="0",
    road="R1",
    confidence=0.25,
    line_position=0.60,
    save_every=10
):
    source = resolve_source(source)

    source_type = (
        "LIVE_CAMERA" if isinstance(source, int)
        else "RECORDED_VIDEO"
    )

    counts = {
        "Car": 0,
        "Motorcycle": 0,
        "Bus": 0,
        "Truck": 0
    }

    started_at = time.time()
    frame_count = 0
    total_counted = 0
    final_status = "ERROR"

    cap = None
    previous_sides = {}
    last_seen = {}
    counted_ids = set()
    consecutive_failures = 0

    print("\n======================================", flush=True)
    print("SMARTFLOW AI - YOLO VEHICLE COUNTER", flush=True)
    print("======================================", flush=True)
    print("Road:", road, flush=True)
    print("Source:", source_type, flush=True)
    print("Model:", MODEL_FILE, flush=True)

    save_status(
        road, counts, source_type, source,
        0, started_at, 0, "STARTING"
    )

    try:
        if not MODEL_FILE.exists():
            raise FileNotFoundError(
                f"YOLO modeli bulunamadi: {MODEL_FILE}"
            )

        print("[INFO] YOLO modeli yukleniyor...", flush=True)
        model = YOLO(str(MODEL_FILE))

        cap = open_camera(source)

        print("[OK] Kamera acildi.", flush=True)
        print("[OK] YOLO + ByteTrack baslatildi.", flush=True)
        print("[INFO] Cikmak icin Q tusuna basin.", flush=True)

        context = FrameContext(
            road=road,
            confidence=confidence,
            line_position=line_position,
            previous_sides=previous_sides,
            last_seen=last_seen,
            counted_ids=counted_ids,
            counts=counts,
            total_counted=total_counted,
            save_every=save_every,
            source=source,
            source_type=source_type,
            started_at=started_at
        )

        save_status(
            road, counts, source_type, source,
            total_counted, started_at, frame_count, "ACTIVE"
        )

        while True:
            success, frame = cap.read()

            if not success or frame is None:
                (
                    cap,
                    consecutive_failures,
                    should_stop,
                    final_status
                ) = handle_failed_frame(
                    cap,
                    source,
                    source_type,
                    consecutive_failures
                )

                if should_stop:
                    break

                continue

            consecutive_failures = 0
            frame_count += 1

            should_stop = process_frame(
                frame,
                model,
                frame_count,
                context
            )

            total_counted = context.total_counted

            if should_stop:
                final_status = "STOPPED"
                break

        if final_status != "ERROR":
            final_status = "STOPPED"

    except KeyboardInterrupt:
        print(
            "\n[INFO] Sayim kullanici tarafindan durduruldu.",
            flush=True
        )
        final_status = "STOPPED"

    except Exception as error:
        final_status = "ERROR"
        print(f"\n[YOLO ERROR] {error}", flush=True)
        raise

    finally:
        if cap is not None:
            cap.release()

        cv2.destroyAllWindows()

        save_status(
            road, counts, source_type, source,
            total_counted, started_at,
            frame_count, final_status
        )

        print_results(
            counts,
            total_counted,
            frame_count,
            final_status
        )


def main():
    parser = argparse.ArgumentParser(
        description="SmartFlow AI YOLO Vehicle Counter"
    )

    parser.add_argument("--source", default="0")
    parser.add_argument(
        "--road",
        default="R1",
        choices=["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
    )
    parser.add_argument("--confidence", type=float, default=0.25)
    parser.add_argument("--line-position", type=float, default=0.60)
    parser.add_argument("--save-every", type=int, default=10)

    args = parser.parse_args()

    if not 0 < args.confidence <= 1:
        parser.error("confidence 0 ile 1 arasinda olmali.")

    if not 0.1 <= args.line_position <= 0.9:
        parser.error("line-position 0.1 ile 0.9 arasinda olmali.")

    if args.save_every < 1:
        parser.error("save-every en az 1 olmali.")

    run_vehicle_counter(
        source=args.source,
        road=args.road,
        confidence=args.confidence,
        line_position=args.line_position,
        save_every=args.save_every
    )


if __name__ == "__main__":
    main()
