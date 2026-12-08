
import json
import re
import subprocess
from pathlib import Path
from datetime import datetime


# ==================================================
# PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

SOURCE_FILE = BASE_DIR / "route_engine" / "dijkstra.cpp"
EXE_FILE = BASE_DIR / "dijkstra_decision.exe"

HISTORY_FILE = DATA_DIR / "decision_route_history.json"

VALID_NODES = {"A", "B", "C", "D", "E"}


# ==================================================
# COMPILE ENGINE
# ==================================================

def compile_engine():

    if not SOURCE_FILE.exists():
        return False, "dijkstra.cpp bulunamadi"

    try:

        needs_compile = (
            not EXE_FILE.exists()
            or SOURCE_FILE.stat().st_mtime > EXE_FILE.stat().st_mtime
        )

        if not needs_compile:
            return True, "Mevcut karar rota motoru kullaniliyor"

        result = subprocess.run(
            [
                "g++",
                "-std=c++17",
                "-O2",
                "route_engine/dijkstra.cpp",
                "-o",
                "dijkstra_decision.exe"
            ],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            encoding="cp1254",
            errors="replace",
            timeout=60
        )

        if result.returncode != 0:
            return False, result.stderr or "Derleme basarisiz"

        if not EXE_FILE.exists():
            return False, "EXE dosyasi olusturulamadi"

        return True, "Dijkstra karar motoru hazir"

    except subprocess.TimeoutExpired:
        return False, "Derleme zaman asimina ugradi"

    except Exception as error:
        return False, str(error)


# ==================================================
# PARSE ROUTE RESULT
# ==================================================

def parse_result(output):

    route_match = re.search(
        r"En uygun rota:\s*([A-E](?:\s*->\s*[A-E])+)",
        output,
        re.IGNORECASE
    )

    cost_match = re.search(
        r"Toplam rota maliyeti:\s*([\d.,]+)",
        output,
        re.IGNORECASE
    )

    roads_match = re.search(
        r"Kullanilan yollar:\s*(.*)",
        output,
        re.IGNORECASE
    )

    route = (
        route_match.group(1).strip()
        if route_match else None
    )

    cost = None

    if cost_match:
        try:
            cost = float(
                cost_match.group(1).replace(",", ".")
            )
        except ValueError:
            pass

    roads = []

    if roads_match:
        roads = re.findall(
            r"R[1-7]",
            roads_match.group(1)
        )

    return route, cost, roads


# ==================================================
# SAVE HISTORY
# ==================================================

def save_history(record):

    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    history = []

    if HISTORY_FILE.exists():

        try:
            with open(
                HISTORY_FILE,
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if isinstance(data, list):
                history = data

        except (OSError, json.JSONDecodeError):
            history = []

    history.insert(0, record)
    history = history[:500]

    temp_file = HISTORY_FILE.with_suffix(".tmp")

    with open(
        temp_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            history,
            file,
            ensure_ascii=False,
            indent=2
        )

    temp_file.replace(HISTORY_FILE)


# ==================================================
# CALCULATE ALTERNATIVE ROUTE
# ==================================================

def calculate_alternative_route(start="A", target="E"):

    start = str(start).strip().upper()
    target = str(target).strip().upper()

    if start not in VALID_NODES:
        return {
            "success": False,
            "error": "Gecersiz baslangic noktasi"
        }

    if target not in VALID_NODES:
        return {
            "success": False,
            "error": "Gecersiz hedef noktasi"
        }

    if start == target:
        return {
            "success": False,
            "error": "Baslangic ve hedef ayni olamaz"
        }

    compiled, message = compile_engine()

    if not compiled:
        return {
            "success": False,
            "error": message
        }

    try:

        result = subprocess.run(
            [
                str(EXE_FILE),
                start,
                target
            ],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            encoding="cp1254",
            errors="replace",
            timeout=30
        )

        output = result.stdout or ""

        route, cost, roads = parse_result(output)

        success = (
            result.returncode == 0
            and route is not None
        )

        record = {
            "time": datetime.now().isoformat(
                timespec="seconds"
            ),
            "start": start,
            "target": target,
            "route": route,
            "roads": roads,
            "cost": cost,
            "status": (
                "SUCCESS" if success else "FAILED"
            )
        }

        save_history(record)

        return {
            "success": success,
            "start": start,
            "target": target,
            "route": route,
            "roads": roads,
            "cost": cost,
            "output": output,
            "message": message
        }

    except subprocess.TimeoutExpired:

        return {
            "success": False,
            "error": "Rota motoru zaman asimina ugradi"
        }

    except Exception as error:

        return {
            "success": False,
            "error": str(error)
        }


