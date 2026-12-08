
from pathlib import Path
from datetime import datetime


class EventLogger:

    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.log_dir = self.base_dir / "logs"
        self.log_dir.mkdir(parents=True, exist_ok=True)

        self.log_file = self.log_dir / "smartflow_events.log"

    def log(self, event, details=""):

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        entry = (
            f"[{timestamp}] "
            f"{event} | {details}\n"
        )

        with open(self.log_file, "a", encoding="utf-8") as file:
            file.write(entry)

    def read_logs(self, limit=100):

        if not self.log_file.exists():
            return []

        with open(self.log_file, "r", encoding="utf-8") as file:
            return file.readlines()[-limit:]

    def clear_logs(self):

        self.log_file.write_text("", encoding="utf-8")

