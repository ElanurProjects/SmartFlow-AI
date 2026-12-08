
import argparse
import json
import os
import time
import threading
import msvcrt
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

stop_event = threading.Event()


def now_text():
    return datetime.now(timezone.utc).isoformat()


def check_terminal_key():
    """PowerShell penceresindeki Q veya ESC tuşunu kontrol eder."""
    try:
        while msvcrt.kbhit():
            key = msvcrt.getwch().lower()

            if key in ("q", "\x1b"):
                print(
                    "\n[INFO] PowerShell cikis komutu algilandi.",
                    flush=True
                )
                stop_event.set()
                return True

    except (OSError, EOFError):
        pass

    return stop_event.is_set()


def keyboard_listener():
    """PowerShell klavyesini arka planda dinler."""
    while not stop_event.is_set():
        if check_terminal_key():
            return

        time.sleep(0.03)


def check_window_key():
    """OpenCV penceresindeki Q veya ESC tuşunu kontrol eder."""
    try:
        key = cv2.waitKey(1) & 0xFF

        if key in (ord("q"), ord("Q"), 27):
            print(
                "[INFO] Kamera penceresinden cikis istendi.",
                flush=True
            )
            stop_event.set()
            return True

    except cv2.error:
        pass

    return stop_event.is_set()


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
                time.sleep(0.3)

        print(
            "[UYARI] JSON dosyasi kilitli. Kayit atlandi.",
            flush=True
        )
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
    road,
    counts,
    source_type,
    source_path,
    total_counted,
    started_at,
    frame_count,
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
        "frame_count": frame_count,
        "status": status
    }

    atomic_save(data)
    return data


def resolve_source(source):
    source = str(source)

    if source.isdigit():
        return int(source)

    path = Path(source)

    candidates = [
        path,
        BASE_DIR / path
    ]

    for candidate in candidates:
        if candidate.exists():
            return str(candidate.resolve())

    raise FileNotFoundError(
        f"Video bulunamadi: {source}"
    )


def print_start_information(road, source_type):
    print("\n======================================", flush=True)
    print("SMARTFLOW AI - YOLO VEHICLE COUNTER", flush=True)
    print("======================================", flush=True)
    print("Road:", road, flush=True)
    print("Source:", source_type, flush=True)
    print("Model:", MODEL_FILE, flush=True)


def create_counter_state():
    return {
        "counts": {
            "Car": 0,
            "Motorcycle": 0,
            "Bus": 0,
            "Truck": 0
        },
        "frame_count": 0,
        "total_counted": 0,
        "previous_sides": {},
        "last_seen": {},
        "counted_ids": set()
    }


def open_camera(source):
    backends = [
        ("DSHOW", cv2.CAP_DSHOW),
        ("MSMF", cv2.CAP_MSMF),
        ("ANY", cv2.CAP_ANY)
    ]

    for backend_name, backend in backends:
        test_cap = cv2.VideoCapture(source, backend)

        if camera_has_frame(test_cap):
            print(
                f"[OK] Kamera backend: {backend_name}",
                flush=True
            )
            return test_cap

        test_cap.release()

    raise RuntimeError("Kameradan goruntu alinamadi.")


def camera_has_frame(cap):
    if not cap.isOpened():
        return False

    success, frame = cap.read()
    return success and frame is not None


def open_video_source(source):
    cap = cv2.VideoCapture(source)

    if not cap.isOpened():
        cap.release()
        raise RuntimeError(
            f"Kamera/video acilamadi: {source}"
        )

    return cap


def initialize_capture(source, source_type):
    if source_type == "LIVE_CAMERA":
        cap = open_camera(source)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        return cap

    return open_video_source(source)


def start_keyboard_listener():
    listener = threading.Thread(
        target=keyboard_listener,
        daemon=True
    )
    listener.start()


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


def get_vehicle_side(center_y, line_y, margin):
    if center_y < line_y - margin:
        return -1

    if center_y > line_y + margin:
        return 1

    return 0


def process_vehicle_crossing(
    track_id,
    class_id,
    current_side,
    state
):
    previous_side = state["previous_sides"].get(track_id)

    crossed = (
        current_side != 0
        and previous_side is not None
        and current_side != previous_side
    )

    if crossed and track_id not in state["counted_ids"]:
        state["counted_ids"].add(track_id)

        vehicle_name = VEHICLE_CLASSES[class_id]
        state["counts"][vehicle_name] += 1
        state["total_counted"] += 1

        print(
            f"[COUNT] {vehicle_name} | "
            f"ID:{track_id} | "
            f"TOTAL:{state['total_counted']}",
            flush=True
        )

    if current_side != 0:
        state["previous_sides"][track_id] = current_side


def draw_vehicle(display, box, class_id, track_id, score):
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


def process_single_detection(
    display,
    track_id,
    class_id,
    box,
    score,
    line_y,
    margin,
    state
):
    if class_id not in VEHICLE_CLASSES:
        return False

    x1, y1, x2, y2 = map(int, box)
    center_y = (y1 + y2) // 2

    current_side = get_vehicle_side(
        center_y,
        line_y,
        margin
    )

    process_vehicle_crossing(
        track_id,
        class_id,
        current_side,
        state
    )

    state["last_seen"][track_id] = state["frame_count"]

    draw_vehicle(
        display,
        (x1, y1, x2, y2),
        class_id,
        track_id,
        score
    )

    return True


def process_detections(display, boxes, line_y, margin, state):
    if boxes.id is None:
        return 0

    track_ids = boxes.id.int().cpu().tolist()
    class_ids = boxes.cls.int().cpu().tolist()
    coordinates = boxes.xyxy.cpu().tolist()
    confidences = boxes.conf.cpu().tolist()

    detection_count = 0

    for track_id, class_id, box, score in zip(
        track_ids,
        class_ids,
        coordinates,
        confidences
    ):
        detected = process_single_detection(
            display,
            track_id,
            class_id,
            box,
            score,
            line_y,
            margin,
            state
        )

        if detected:
            detection_count += 1

    return detection_count


def remove_stale_tracks(state):
    stale_ids = [
        track_id
        for track_id, last_frame in state["last_seen"].items()
        if state["frame_count"] - last_frame > 90
    ]

    for track_id in stale_ids:
        state["last_seen"].pop(track_id, None)
        state["previous_sides"].pop(track_id, None)
        state["counted_ids"].discard(track_id)


def draw_frame_information(
    display,
    road,
    total_counted,
    detection_count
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


def process_frame(
    model,
    frame,
    road,
    confidence,
    line_position,
    state
):
    results = model.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        classes=list(VEHICLE_CLASSES.keys()),
        conf=confidence,
        iou=0.50,
        verbose=False
    )

    if check_terminal_key():
        return None

    display = frame.copy()

    height, width = frame.shape[:2]
    line_y = int(height * line_position)
    margin = max(5, int(height * 0.015))

    draw_counting_line(display, width, line_y)

    detection_count = 0

    if results and results[0].boxes is not None:
        detection_count = process_detections(
            display,
            results[0].boxes,
            line_y,
            margin,
            state
        )

    remove_stale_tracks(state)

    draw_frame_information(
        display,
        road,
        state["total_counted"],
        detection_count
    )

    return display


def is_window_closed(window_name):
    try:
        return (
            cv2.getWindowProperty(
                window_name,
                cv2.WND_PROP_VISIBLE
            ) < 1
        )

    except cv2.error:
        return True


def save_current_status(
    road,
    state,
    source_type,
    source,
    started_at,
    status
):
    return save_status(
        road,
        state["counts"],
        source_type,
        source,
        state["total_counted"],
        started_at,
        state["frame_count"],
        status
    )


def run_frame_loop(
    cap,
    model,
    road,
    source_type,
    source,
    confidence,
    line_position,
    save_every,
    started_at,
    state
):
    window_name = "SMARTFLOW AI - YOLO VEHICLE COUNTER"

    cv2.namedWindow(
        window_name,
        cv2.WINDOW_NORMAL
    )

    print("[OK] Kamera acildi.", flush=True)
    print("[OK] YOLO + ByteTrack baslatildi.", flush=True)
    print(
        "[INFO] Cikis: Kamera penceresinde Q/ESC "
        "veya PowerShell'de Q/ESC",
        flush=True
    )

    while not stop_event.is_set():
        if check_terminal_key():
            break

        success, frame = cap.read()

        if not success or frame is None:
            print(
                "[INFO] Goruntu akisi sona erdi.",
                flush=True
            )
            break

        state["frame_count"] += 1

        display = process_frame(
            model,
            frame,
            road,
            confidence,
            line_position,
            state
        )

        if display is None:
            break

        cv2.imshow(window_name, display)

        if check_window_key():
            break

        if state["frame_count"] % save_every == 0:
            save_current_status(
                road,
                state,
                source_type,
                source,
                started_at,
                "ACTIVE"
            )

        if is_window_closed(window_name):
            print(
                "[INFO] Kamera penceresi kapatildi.",
                flush=True
            )
            break


def print_final_summary(state, final_status):
    print("\n======================================", flush=True)
    print("SAYIM SONUCU", flush=True)
    print("======================================", flush=True)

    for vehicle, count in state["counts"].items():
        print(
            f"{vehicle:12}: {count}",
            flush=True
        )

    print("TOPLAM:", state["total_counted"], flush=True)
    print("KARE:", state["frame_count"], flush=True)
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
        "LIVE_CAMERA"
        if isinstance(source, int)
        else "RECORDED_VIDEO"
    )

    state = create_counter_state()
    started_at = time.time()
    final_status = "STOPPED"
    cap = None

    stop_event.clear()

    print_start_information(road, source_type)

    save_current_status(
        road,
        state,
        source_type,
        source,
        started_at,
        "STARTING"
    )

    try:
        if not MODEL_FILE.exists():
            raise FileNotFoundError(
                f"YOLO modeli bulunamadi: {MODEL_FILE}"
            )

        print("[INFO] YOLO modeli yukleniyor...", flush=True)
        model = YOLO(str(MODEL_FILE))

        cap = initialize_capture(source, source_type)

        start_keyboard_listener()

        run_frame_loop(
            cap,
            model,
            road,
            source_type,
            source,
            confidence,
            line_position,
            save_every,
            started_at,
            state
        )

    except KeyboardInterrupt:
        print(
            "\n[INFO] Ctrl+C ile durduruldu.",
            flush=True
        )

    except Exception as error:
        final_status = "ERROR"

        print(
            f"\n[YOLO ERROR] {error}",
            flush=True
        )
        raise

    finally:
        stop_event.set()

        if cap is not None:
            cap.release()

        cv2.destroyAllWindows()

        save_current_status(
            road,
            state,
            source_type,
            source,
            started_at,
            final_status
        )

        print_final_summary(state, final_status)


def build_argument_parser():
    parser = argparse.ArgumentParser(
        description="SmartFlow AI YOLO Vehicle Counter"
    )

    parser.add_argument("--source", default="0")

    parser.add_argument(
        "--road",
        default="R1",
        choices=["R1", "R2", "R3", "R4", "R5", "R6", "R7"]
    )

    parser.add_argument(
        "--confidence",
        type=float,
        default=0.25
    )

    parser.add_argument(
        "--line-position",
        type=float,
        default=0.60
    )

    parser.add_argument(
        "--save-every",
        type=int,
        default=10
    )

    return parser


def validate_arguments(parser, args):
    if not 0 < args.confidence <= 1:
        parser.error(
            "confidence 0 ile 1 arasinda olmali."
        )

    if not 0.1 <= args.line_position <= 0.9:
        parser.error(
            "line-position 0.1 ile 0.9 arasinda olmali."
        )

    if args.save_every < 1:
        parser.error(
            "save-every en az 1 olmali."
        )


def main():
    parser = build_argument_parser()
    args = parser.parse_args()

    validate_arguments(parser, args)

    run_vehicle_counter(
        source=args.source,
        road=args.road,
        confidence=args.confidence,
        line_position=args.line_position,
        save_every=args.save_every
    )


if __name__ == "__main__":
    main()
