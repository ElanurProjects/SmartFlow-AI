from pathlib import Path
import csv
import importlib.util
import shutil
import platform
import sys

ROOT = Path(__file__).resolve().parent

checks = []

def check(name, condition, detail=""):
    status = "OK" if condition else "MISSING / ERROR"
    checks.append(condition)
    print(f"[{status}] {name}")
    if detail:
        print(f"       {detail}")

print("\n========== SMARTFLOW AI SYSTEM DIAGNOSTICS ==========\n")

# 1. Project files
required_files = [
    "desktop_ui/main.py",
    "desktop_ui/dashboard.py",
    "desktop_ui/traffic_map.py",
    "desktop_ui/ai_panel.py",
    "desktop_ui/route_panel.py",
    "desktop_ui/simulation_view.py",
    "desktop_ui/system_monitor.py",
    "desktop_ui/analytics_panel.py",
    "desktop_ui/decision_panel.py",
    "desktop_ui/event_history.py",
    "desktop_ui/event_logger.py",
    "ai_engine/main.py",
    "route_engine/dijkstra.cpp",
    "processor/traffic_risk.asm",
    "data/extended_traffic.csv",
    "data/ai_prediction.txt",
]

print("1. PROJECT FILES")
for relative in required_files:
    path = ROOT / relative
    check(relative, path.is_file())

# 2. Python environment
print("\n2. PYTHON ENVIRONMENT")
print("Python:", sys.version.split()[0])
print("OS:", platform.platform())

for module in ["PySide6", "numpy", "pandas", "sklearn", "scipy"]:
    check(
        f"Python package: {module}",
        importlib.util.find_spec(module) is not None
    )

# 3. Dataset
print("\n3. TRAFFIC DATASET")
dataset = ROOT / "data" / "extended_traffic.csv"

if dataset.exists():
    try:
        with dataset.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter=";")
            headers = reader.fieldnames or []
            rows = list(reader)

        check("Dataset has columns", bool(headers), str(headers))
        check("Dataset has records", len(rows) > 0, f"Rows: {len(rows)}")

        road_col = next(
            (c for c in ["road", "road_id", "Road"] if c in headers),
            None
        )
        vehicle_col = next(
            (c for c in ["vehicle_count", "Vehicle_Count"] if c in headers),
            None
        )

        check("Road column", road_col is not None, str(road_col))
        check("Vehicle count column", vehicle_col is not None, str(vehicle_col))
    except Exception as e:
        check("Dataset readable", False, str(e))
else:
    print("[SKIPPED] Dataset file does not exist.")

# 4. AI prediction output
print("\n4. AI PREDICTION FILE")
prediction_file = ROOT / "data" / "ai_prediction.txt"

if prediction_file.exists():
    try:
        lines = [
            line.strip()
            for line in prediction_file.read_text(
                encoding="utf-8-sig"
            ).splitlines()
            if line.strip()
        ]

        valid = []
        invalid = []

        for line in lines:
            if ";" not in line:
                invalid.append(line)
                continue

            road, value = line.split(";", 1)

            try:
                float(value.strip())
                valid.append((road.strip(), value.strip()))
            except ValueError:
                invalid.append(line)

        check("Prediction records exist", len(lines) > 0, f"Lines: {len(lines)}")
        check("Prediction format road;value", len(valid) > 0, f"Valid: {len(valid)}")
        check("No invalid prediction lines", len(invalid) == 0, str(invalid[:3]))

        for road, value in valid[:5]:
            print(f"       {road}: {value}")

    except Exception as e:
        check("Prediction file readable", False, str(e))
else:
    check("Prediction file exists", False)

# 5. C++ compiler
print("\n5. C++ BUILD ENVIRONMENT")
compiler = (
    shutil.which("g++")
    or shutil.which("clang++")
    or shutil.which("cl")
)

check("C++ compiler available", compiler is not None, compiler or "No compiler found")

# 6. Summary
print("\n========== SUMMARY ==========")
passed = sum(checks)
total = len(checks)

print(f"Passed: {passed}/{total}")
print(f"Failed: {total - passed}/{total}")

if passed == total:
    print("SYSTEM FILE CHECK: ALL CHECKS PASSED")
else:
    print("SYSTEM FILE CHECK: REVIEW FAILED ITEMS")

print("\nThis diagnostic checks files and environment,")
print("not the full runtime behavior of every module.")
