
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
TARGET = BASE_DIR / "desktop_ui" / "traffic_map.py"

if not TARGET.exists():
    raise FileNotFoundError(
        f"traffic_map.py bulunamadi: {TARGET}"
    )

source = TARGET.read_text(encoding="utf-8")

backup = TARGET.with_name("traffic_map_backup.py")
backup.write_text(source, encoding="utf-8")

if "LIVE TRAFFIC DATA CONNECTION" in source:
    print("Live map connection already exists.")
    raise SystemExit(0)

source = source.replace(
    "import os\nimport sys\nimport math",
    "import os\nimport sys\nimport math\nimport json\nfrom datetime import datetime"
)

source = source.replace(
    '        self.predictions = {}\n'
    '        self.selected_route = []\n'
    '        self.animation_phase = 0',
    '        self.predictions = {}\n'
    '        self.live_data = {}\n'
    '        self.live_timestamp = "--"\n'
    '        self.live_connected = False\n'
    '        self.selected_route = []\n'
    '        self.animation_phase = 0'
)

start = source.index("    def load_predictions(self):")
end = source.index("    def refresh_predictions(self):")

new_method = '''    # LIVE TRAFFIC DATA CONNECTION

    def load_predictions(self):

        try:
            new_predictions = (
                TrafficDataManager.load_predictions(
                    self.prediction_path,
                    require_all=True
                )
            )

            self.predictions = new_predictions

        except (TrafficDataError, OSError, ValueError):
            self.predictions = {}

        live_path = os.path.join(
            BASE_DIR, "data", "live_traffic.json"
        )

        try:
            with open(
                live_path, "r", encoding="utf-8"
            ) as file:

                live_records = json.load(file)

            if not isinstance(live_records, list):
                raise ValueError("Invalid live data format")

            updated_predictions = self.predictions.copy()

            for record in live_records:

                road = record.get("road")

                if road not in (
                    "R1", "R2", "R3", "R4",
                    "R5", "R6", "R7"
                ):
                    continue

                vehicles = max(
                    0, int(record["vehicle_count"])
                )

                speed = max(
                    0, float(record["average_speed"])
                )

                # Simulation-based traffic risk index.
                # This is not a trained AI prediction.
                vehicle_factor = min(
                    vehicles / 600.0, 1.0
                )

                speed_factor = (
                    1.0 - min(speed, 120.0) / 120.0
                )

                risk = min(
                    100.0,
                    max(
                        0.0,
                        (
                            vehicle_factor * 65
                            + speed_factor * 35
                        )
                    )
                )

                updated_predictions[road] = risk

            self.predictions = updated_predictions
            self.live_data = {
                record.get("road"): record
                for record in live_records
                if record.get("road")
            }

            self.live_connected = True
            self.live_timestamp = datetime.now().strftime(
                "%H:%M:%S"
            )

        except (OSError, ValueError, TypeError, KeyError):

            self.live_connected = False
            self.live_data = {}

'''

source = source[:start] + new_method + source[end:]

source = source.replace(
    '"NETWORK MONITORING",\n            9, self.GREEN, True',
    '"SIMULATED LIVE FEED",\n            9, self.GREEN, True'
)

source = source.replace(
    '"ACTIVE",\n            8, self.MUTED, True',
    'self.live_timestamp if self.live_connected else "OFFLINE",\n            8, self.GREEN if self.live_connected else self.RED, True'
)

source = source.replace(
    '        self.draw_text(\n            painter, 1115, 59,\n            self.live_timestamp if self.live_connected else "OFFLINE",\n            8, self.GREEN if self.live_connected else self.RED, True\n        )',
    '        self.draw_text(\n            painter, 1115, 59,\n            self.live_timestamp if self.live_connected else "OFFLINE",\n            8, self.GREEN if self.live_connected else self.RED, True\n        )'
)

TARGET.write_text(source, encoding="utf-8")

print("=" * 50)
print("SMARTFLOW LIVE MAP CONNECTION")
print("Traffic Map updated successfully.")
print("Backup created: traffic_map_backup.py")
print("=" * 50)
