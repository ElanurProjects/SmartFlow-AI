
import os
import json
import cv2
import argparse

from datetime import datetime
from ultralytics import YOLO


BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)

DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_FILE = os.path.join(DATA_DIR, "vehicle_count.json")

MODEL_NAME = "yolov8n.pt"

# COCO dataset class IDs
VEHICLE_CLASSES = {
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck"
}

DISPLAY_NAMES = {
    "car": "CAR",
    "motorcycle": "MOTORCYCLE",
    "bus": "BUS",
    "truck": "TRUCK"
}


def save_results(counts, source, total):
    os.makedirs(DATA_DIR, exist_ok=True)

    result = {
        "timestamp": datetime.now().isoformat(
            timespec="seconds"
        ),
        "source": str(source),
        "method": "YOLO + ByteTrack",
        "total_counted": total,
        "vehicle_counts": counts
    }

    temporary_file = OUTPUT_FILE + ".tmp"

    with open(
        temporary_file,
        "w",
        encoding="utf-8"
    ) as file:
        json.dump(
            result,
            file,
            indent=4,
            ensure_ascii=False
        )

    os.replace(temporary_file, OUTPUT_FILE)


def parse_source(value):
    if value.isdigit():
        return int(value)

    return value


def create_counter_state():
    return {
        "counts": {
            "car": 0,
            "motorcycle": 0,
            "bus": 0,
            "truck": 0
        },
        "counted_ids": set(),
        "previous_positions": {},
        "frame_number": 0,
        "total_counted": 0
    }


def print_start_information():
    print("=" * 60)
    print("       SMARTFLOW | YOLO VEHICLE COUNTER")
    print("=" * 60)
    print("[1] Loading YOLO model...")
    print("[OK] YOLO model loaded.")
    print("[2] Opening camera/video...")


def open_video_source(source):
    capture = cv2.VideoCapture(source)

    if not capture.isOpened():
        print("[ERROR] Camera or video could not be opened.")
        capture.release()
        return None

    print("[OK] Video source opened.")
    print("[INFO] Press Q to stop.")
    print("[INFO] Vehicles are counted when crossing the line.")

    return capture


def draw_counting_line(frame, line_y, width):
    cv2.line(
        frame,
        (0, line_y),
        (width, line_y),
        (0, 255, 255),
        2
    )

    cv2.putText(
        frame,
        "COUNTING LINE",
        (12, max(25, line_y - 10)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2
    )


def draw_vehicle(frame, box, track_id, vehicle_type, score, counted):
    x1, y1, x2, y2 = map(int, box)

    center_x = (x1 + x2) // 2
    center_y = (y1 + y2) // 2

    label = (
        f"{DISPLAY_NAMES[vehicle_type]} "
        f"ID:{track_id} {score:.2f}"
    )

    color = (
        (0, 220, 120)
        if counted
        else (255, 170, 40)
    )

    cv2.rectangle(
        frame,
        (x1, y1),
        (x2, y2),
        color,
        2
    )

    cv2.circle(
        frame,
        (center_x, center_y),
        4,
        (0, 255, 255),
        -1
    )

    cv2.putText(
        frame,
        label,
        (x1, max(20, y1 - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.48,
        color,
        2
    )

    return center_y


def has_crossed_line(previous_y, center_y, line_y):
    return (
        (previous_y < line_y <= center_y)
        or
        (previous_y > line_y >= center_y)
    )


def update_vehicle_count(
    track_id,
    vehicle_type,
    center_y,
    line_y,
    state
):
    previous_y = state["previous_positions"].get(track_id)

    crossed_line = (
        previous_y is not None
        and track_id not in state["counted_ids"]
        and has_crossed_line(previous_y, center_y, line_y)
    )

    if crossed_line:
        state["counted_ids"].add(track_id)
        state["counts"][vehicle_type] += 1
        state["total_counted"] += 1

    state["previous_positions"][track_id] = center_y


def process_single_vehicle(
    frame,
    box,
    track_id,
    class_id,
    score,
    line_y,
    state
):
    if class_id not in VEHICLE_CLASSES:
        return

    vehicle_type = VEHICLE_CLASSES[class_id]

    center_y = draw_vehicle(
        frame,
        box,
        track_id,
        vehicle_type,
        score,
        track_id in state["counted_ids"]
    )

    update_vehicle_count(
        track_id,
        vehicle_type,
        center_y,
        line_y,
        state
    )

    # Update the display color after a vehicle is counted.
    if track_id in state["counted_ids"]:
        draw_vehicle(
            frame,
            box,
            track_id,
            vehicle_type,
            score,
            True
        )


def process_detections(frame, boxes, line_y, state):
    if boxes is None or boxes.id is None:
        return

    coordinates = boxes.xyxy.cpu().tolist()
    track_ids = boxes.id.int().cpu().tolist()
    class_ids = boxes.cls.int().cpu().tolist()
    confidences = boxes.conf.cpu().tolist()

    for box, track_id, class_id, score in zip(
        coordinates,
        track_ids,
        class_ids,
        confidences
    ):
        process_single_vehicle(
            frame,
            box,
            track_id,
            class_id,
            score,
            line_y,
            state
        )


def draw_dashboard(frame, state):
    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (10, 10),
        (310, 155),
        (8, 20, 35),
        -1
    )

    frame = cv2.addWeighted(
        overlay,
        0.78,
        frame,
        0.22,
        0
    )

    counts = state["counts"]

    display_lines = [
        f"TOTAL COUNTED: {state['total_counted']}",
        f"CARS: {counts['car']}",
        f"MOTORCYCLES: {counts['motorcycle']}",
        f"BUSES: {counts['bus']}",
        f"TRUCKS: {counts['truck']}"
    ]

    for index, line in enumerate(display_lines):
        cv2.putText(
            frame,
            line,
            (22, 35 + index * 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.58,
            (80, 220, 255),
            2
        )

    return frame


def process_frame(model, frame, confidence, state):
    state["frame_number"] += 1

    height, width = frame.shape[:2]
    line_y = int(height * 0.60)

    results = model.track(
        frame,
        persist=True,
        tracker="bytetrack.yaml",
        conf=confidence,
        classes=list(VEHICLE_CLASSES.keys()),
        verbose=False
    )

    annotated = frame.copy()

    draw_counting_line(
        annotated,
        line_y,
        width
    )

    boxes = results[0].boxes if results else None

    process_detections(
        annotated,
        boxes,
        line_y,
        state
    )

    return draw_dashboard(annotated, state)


def save_periodic_results(source, state):
    if state["frame_number"] % 10 != 0:
        return

    save_results(
        state["counts"],
        source,
        state["total_counted"]
    )


def display_frame(frame):
    cv2.imshow(
        "SMARTFLOW | YOLO VEHICLE COUNTER",
        frame
    )

    return cv2.waitKey(1) & 0xFF


def print_final_results(state):
    print("\n" + "=" * 50)
    print("       VEHICLE COUNTING RESULTS")
    print("=" * 50)

    for vehicle, count in state["counts"].items():
        print(f"{vehicle.upper():15} : {count}")

    print("-" * 50)
    print(f"TOTAL COUNTED  : {state['total_counted']}")
    print(f"RESULT FILE    : {OUTPUT_FILE}")
    print("=" * 50)


def run_counting_loop(capture, model, source, confidence, state):
    while True:
        success, frame = capture.read()

        if not success:
            print(
                "[INFO] Video ended or camera frame unavailable."
            )
            break

        annotated = process_frame(
            model,
            frame,
            confidence,
            state
        )

        key = display_frame(annotated)

        save_periodic_results(source, state)

        if key == ord("q"):
            print("[INFO] User stopped the counter.")
            break


def run_vehicle_counter(source, confidence):
    print_start_information()

    model = YOLO(MODEL_NAME)

    capture = open_video_source(source)

    if capture is None:
        return

    state = create_counter_state()

    try:
        run_counting_loop(
            capture,
            model,
            source,
            confidence,
            state
        )

    except KeyboardInterrupt:
        print("[INFO] Counter interrupted.")

    finally:
        save_results(
            state["counts"],
            source,
            state["total_counted"]
        )

        capture.release()
        cv2.destroyAllWindows()

        print_final_results(state)


def build_argument_parser():
    parser = argparse.ArgumentParser(
        description="SmartFlow YOLO Vehicle Counter"
    )

    parser.add_argument(
        "--source",
        default="0",
        help="Camera index or video file path"
    )

    parser.add_argument(
        "--confidence",
        type=float,
        default=0.35,
        help="Detection confidence threshold"
    )

    return parser


def main():
    parser = build_argument_parser()
    args = parser.parse_args()

    source = parse_source(args.source)

    run_vehicle_counter(
        source,
        args.confidence
    )


if __name__ == "__main__":
    main()
