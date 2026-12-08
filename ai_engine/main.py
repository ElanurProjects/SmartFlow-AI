
import os
import sys
import csv
import json
import re
import subprocess
from collections import deque
from datetime import datetime, timezone


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

PREDICTION_FILE = os.path.join(DATA_DIR, "ai_prediction.txt")
LIVE_TRAFFIC_FILE = os.path.join(DATA_DIR, "live_traffic.json")
SCENARIO_FILE = os.path.join(DATA_DIR, "traffic_scenario.txt")
HISTORY_FILE = os.path.join(DATA_DIR, "route_history.csv")

VALID_NODES = ["A", "B", "C", "D", "E"]
REQUIRED_ROADS = [f"R{i}" for i in range(1, 8)]
MAX_LIVE_AGE_SECONDS = 180

LOCATION_ALIASES = {
    "A": ["A", "KADIKOY"],
    "B": ["B", "ACIBADEM"],
    "C": ["C", "USKUDAR"],
    "D": ["D", "ATASEHIR"],
    "E": ["E", "KOZYATAGI"]
}

GRAPH = {
    "A": {"B": "R1", "C": "R2"},
    "B": {"A": "R1", "C": "R5", "D": "R3"},
    "C": {"A": "R2", "B": "R5", "D": "R4", "E": "R7"},
    "D": {"B": "R3", "C": "R4", "E": "R6"},
    "E": {"D": "R6", "C": "R7"}
}


# =====================================================
# GENERAL
# =====================================================

def run_module(title, command):
    print("\n" + "=" * 55)
    print(title)
    print("=" * 55)

    try:
        result = subprocess.run(
            command,
            cwd=BASE_DIR,
            check=False
        )
        return result.returncode

    except Exception as error:
        print("Modul hatasi:", error)
        return 1


def run_captured(command, input_text=None):
    """
    Windows Turkce karakter kodlamasi icin guvenli subprocess.
    Compiler ve C++ program ciktilarini cp1254 olarak okur.
    """

    return subprocess.run(
        command,
        cwd=BASE_DIR,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="cp1254",
        errors="replace",
        check=False
    )


def normalize_location(value):
    value = str(value).strip().upper()

    replacements = {
        "İ": "I",
        "Ş": "S",
        "Ü": "U",
        "Ö": "O",
        "Ç": "C",
        "Ğ": "G"
    }

    for old, new in replacements.items():
        value = value.replace(old, new)

    return " ".join(value.split())


def resolve_node(value):
    normalized = normalize_location(value)

    for node, aliases in LOCATION_ALIASES.items():
        for alias in aliases:
            if normalized == normalize_location(alias):
                return node

    return None


def autocomplete_location(prompt):
    names = [
        alias
        for aliases in LOCATION_ALIASES.values()
        for alias in aliases
    ]

    while True:
        value = input(prompt).strip()

        if not value:
            print("Bos birakmayin.")
            continue

        normalized = normalize_location(value)

        exact = [
            name for name in names
            if normalize_location(name) == normalized
        ]

        if exact:
            return exact[0]

        matches = [
            name for name in names
            if normalize_location(name).startswith(normalized)
            and len(normalized) >= 2
        ]

        if len(matches) == 1:
            print("Konum eslesmesi:", matches[0])
            return matches[0]

        if len(matches) > 1:
            print("Olası konumlar:", ", ".join(matches))
        else:
            print(
                "Konum bulunamadi. "
                "A, B, C, D, E veya konum adini girin."
            )


def get_route_inputs():
    print("\nKULLANILABILIR KONUM NOKTALARI")

    for node, aliases in LOCATION_ALIASES.items():
        print(f"{node} - {aliases[1].title()}")

    start_name = autocomplete_location("Baslangic konumu: ")
    target_name = autocomplete_location("Hedef konumu: ")

    start = resolve_node(start_name)
    target = resolve_node(target_name)

    if start is None or target is None or start == target:
        print("Gecersiz baslangic veya hedef.")
        return None, None, None, None

    return start_name, target_name, start, target


# =====================================================
# BFS / DFS
# =====================================================

def bfs(start, target):
    visited = set()
    queue = deque([[start]])

    while queue:
        path = queue.popleft()
        node = path[-1]

        if node == target:
            return path

        if node in visited:
            continue

        visited.add(node)

        for neighbor in GRAPH[node]:
            if neighbor not in visited:
                queue.append(path + [neighbor])

    return None


def dfs(start, target):
    visited = set()
    stack = [[start]]

    while stack:
        path = stack.pop()
        node = path[-1]

        if node == target:
            return path

        if node in visited:
            continue

        visited.add(node)

        for neighbor in reversed(list(GRAPH[node])):
            if neighbor not in visited:
                stack.append(path + [neighbor])

    return None


def run_graph_lab():
    print("\n========== GRAPH ALGORITHM LAB ==========")
    print("[1] BFS")
    print("[2] DFS")
    print("[3] Graf istatistikleri")

    choice = input("Secim: ").strip()

    if choice == "3":
        graph_statistics()
        return

    if choice not in ("1", "2"):
        return

    _, _, start, target = get_route_inputs()

    if start is None:
        return

    path = bfs(start, target) if choice == "1" else dfs(start, target)

    if path:
        print("Bulunan yol:", " -> ".join(path))
        print("Kenar sayisi:", len(path) - 1)
    else:
        print("Hedefe ulasilamiyor.")


def graph_statistics():
    print("\n========== GRAPH STATISTICS ==========")

    print("Dugum sayisi:", len(GRAPH))
    print("Baglanti sayisi:", sum(len(x) for x in GRAPH.values()) // 2)

    for node, edges in GRAPH.items():
        print(f"{node} | Baglanti sayisi: {len(edges)}")

    reachable = 0
    total = 0

    for start in GRAPH:
        for target in GRAPH:
            if start == target:
                continue

            total += 1

            if bfs(start, target):
                reachable += 1

    print(f"Erisilebilir dugum ciftleri: {reachable}/{total}")


# =====================================================
# SCENARIO
# =====================================================

def get_current_scenario():
    if not os.path.exists(SCENARIO_FILE):
        return "NORMAL"

    try:
        with open(SCENARIO_FILE, "r", encoding="utf-8") as file:
            return file.read().strip().upper() or "NORMAL"

    except OSError:
        return "NORMAL"


def check_scenario_file():
    os.makedirs(DATA_DIR, exist_ok=True)

    if not os.path.exists(SCENARIO_FILE):
        with open(SCENARIO_FILE, "w", encoding="utf-8") as file:
            file.write("NORMAL")

    scenario = get_current_scenario()

    if scenario not in ["NORMAL", "MORNING_PEAK", "RAIN_ACCIDENT"]:
        print("Gecersiz trafik senaryosu:", scenario)
        return False

    print("Aktif trafik senaryosu:", scenario)
    return True


# =====================================================
# ROUTE HISTORY
# =====================================================

def save_route_history(
    start,
    target,
    scenario,
    route,
    cost,
    status
):
    os.makedirs(DATA_DIR, exist_ok=True)

    file_exists = (
        os.path.exists(HISTORY_FILE)
        and os.path.getsize(HISTORY_FILE) > 0
    )

    try:
        with open(
            HISTORY_FILE,
            "a",
            newline="",
            encoding="utf-8-sig"
        ) as file:

            writer = csv.writer(file, delimiter=";")

            if not file_exists:
                writer.writerow([
                    "Tarih",
                    "Baslangic",
                    "Hedef",
                    "Senaryo",
                    "Bulunan_Rota",
                    "Toplam_Maliyet",
                    "Durum"
                ])

            writer.writerow([
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                start,
                target,
                scenario,
                route,
                cost,
                status
            ])

        print("[ROUTE HISTORY] Kayit tamamlandi.")

    except OSError as error:
        print("Rota gecmisi kaydedilemedi:", error)


# =====================================================
# C++ DIJKSTRA
# =====================================================

def compile_dijkstra():
    source = os.path.join(
        BASE_DIR,
        "route_engine",
        "dijkstra.cpp"
    )

    executable = os.path.join(BASE_DIR, "dijkstra.exe")

    if not os.path.exists(source):
        print("dijkstra.cpp bulunamadi!")
        return False

    print("\nC++ DIJKSTRA MOTORU DERLENIYOR...")

    try:
        result = run_captured([
            "g++",
            "-std=c++17",
            "-O2",
            "-Wall",
            "-Wextra",
            source,
            "-o",
            executable
        ])

        if result.stdout:
            print(result.stdout)

        if result.stderr:
            print(result.stderr)

        if result.returncode != 0:
            print("C++ derleme basarisiz.")
            return False

        if not os.path.isfile(executable):
            print("Derleme sonrasi dijkstra.exe olusturulamadi.")
            return False

        print("[OK] C++ Dijkstra motoru derlendi.")
        return True

    except FileNotFoundError:
        print("g++ bulunamadi. MinGW/GCC kurulumunu kontrol edin.")
        return False

    except Exception as error:
        print("Derleme hatasi:", error)
        return False


def extract_route_result(output):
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

    route = route_match.group(1) if route_match else "NOT_FOUND"
    cost = ""

    if cost_match:
        try:
            cost = float(cost_match.group(1).replace(",", "."))
        except ValueError:
            pass

    return route, cost


def resolve_dijkstra_inputs(start, target):
    if start is None or target is None:
        start_name, target_name, start, target = get_route_inputs()

        if start is None:
            return None, None, None, None

    else:
        start = resolve_node(start)
        target = resolve_node(target)
        start_name = start
        target_name = target

    if start is None or target is None or start == target:
        print("Gecersiz baslangic/hedef.")
        return None, None, None, None

    return start_name, target_name, start, target


def save_failed_route(start, target, scenario, status):
    save_route_history(
        start,
        target,
        scenario,
        "NOT_CALCULATED",
        "",
        status
    )


def run_live_prediction():
    prediction_script = os.path.join(
        BASE_DIR,
        "ai_engine",
        "live_prediction.py"
    )

    return run_module(
        "LIVE AI PREDICTION",
        [sys.executable, "-u", prediction_script]
    )


def execute_dijkstra(start, target, start_name, target_name, scenario):
    executable = os.path.join(BASE_DIR, "dijkstra.exe")

    try:
        result = run_captured([
            executable,
            start,
            target
        ])

        print(result.stdout or "")

        if result.stderr:
            print("C++ STDERR:")
            print(result.stderr)

        route, cost = extract_route_result(result.stdout or "")

        status = (
            "SUCCESS"
            if result.returncode == 0 and route != "NOT_FOUND"
            else "FAILED"
        )

        save_route_history(
            start_name,
            target_name,
            scenario,
            route,
            cost,
            status
        )

        if status != "SUCCESS":
            print("Rota hesaplama basarisiz.")
            return 1

        return 0

    except Exception as error:
        print("Rota motoru hatasi:", error)

        save_failed_route(
            start_name,
            target_name,
            scenario,
            "EXECUTION_FAILED"
        )

        return 1


def run_ai_dijkstra(start=None, target=None):
    print("\n========== SMARTFLOW AI ROUTE ENGINE ==========")

    start_name, target_name, start, target = resolve_dijkstra_inputs(
        start,
        target
    )

    if start is None:
        return 1

    if not check_scenario_file():
        return 1

    scenario = get_current_scenario()

    result = run_live_prediction()

    if result != 0 or not os.path.exists(PREDICTION_FILE):
        print("AI tahmini basarisiz.")

        save_failed_route(
            start_name,
            target_name,
            scenario,
            "PREDICTION_FAILED"
        )

        return 1

    if not compile_dijkstra():
        save_failed_route(
            start_name,
            target_name,
            scenario,
            "COMPILATION_FAILED"
        )
        return 1

    return execute_dijkstra(
        start,
        target,
        start_name,
        target_name,
        scenario
    )


# =====================================================
# LIVE TRAFFIC VALIDATION
# =====================================================

def load_live_traffic_records():
    if not os.path.exists(LIVE_TRAFFIC_FILE):
        print("Canli trafik dosyasi bulunamadi.")
        return None

    try:
        with open(LIVE_TRAFFIC_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

    except Exception as error:
        print("Trafik verisi okunamadi:", error)
        return None

    if not isinstance(data, list):
        print("Gecersiz trafik veri formati.")
        return None

    records = {}

    for item in data:
        if isinstance(item, dict):
            road = str(item.get("road", "")).upper()

            if road:
                records[road] = item

    return records


def validate_road_timestamp(road, item, now):
    try:
        recorded = datetime.fromisoformat(
            str(item.get("timestamp")).replace("Z", "+00:00")
        )

        if recorded.tzinfo is None:
            recorded = recorded.astimezone()

        age = (
            now - recorded.astimezone(timezone.utc)
        ).total_seconds()

    except Exception:
        print(f"{road} | INVALID TIMESTAMP | BLOCKED")
        return None

    if age < -30 or age > MAX_LIVE_AGE_SECONDS:
        print(f"{road} | STALE OR FUTURE DATA | BLOCKED")
        return None

    return age


def validate_road_source(road, item):
    source = str(item.get("source", "")).upper()

    if source not in ["TOMTOM_REAL", "SIMULATED"]:
        print(f"{road} | UNKNOWN SOURCE | BLOCKED")
        return None

    return source


def verify_single_road(road, records, now):
    item = records.get(road)

    if item is None:
        print(f"{road} | MISSING | BLOCKED")
        return None

    source = validate_road_source(road, item)

    if source is None:
        return None

    age = validate_road_timestamp(road, item, now)

    if age is None:
        return None

    print(
        f"{road} | {source} | "
        f"{int(max(0, age))} sec ago | VALID"
    )

    return source


def print_live_validation_summary(real_count, simulated_count, invalid):
    print("\nTomTom real:", real_count)
    print("Simulated:", simulated_count)
    print("Invalid:", invalid)

    if invalid:
        print("Canli veri dogrulamasi basarisiz.")
        return False

    if simulated_count:
        print("UYARI: Simulasyon verileri de kullaniliyor.")
    else:
        print("Tum yollar TomTom gercek veri kaynagindan geliyor.")

    return True


def validate_live_traffic():
    records = load_live_traffic_records()

    if records is None:
        return False

    now = datetime.now(timezone.utc)

    invalid = 0
    real_count = 0
    simulated_count = 0

    print("\nLIVE TRAFFIC SOURCE VERIFICATION")

    for road in REQUIRED_ROADS:
        source = verify_single_road(road, records, now)

        if source is None:
            invalid += 1
            continue

        if source == "TOMTOM_REAL":
            real_count += 1
        else:
            simulated_count += 1

    return print_live_validation_summary(
        real_count,
        simulated_count,
        invalid
    )


def run_live_verified_dijkstra():
    print("\n========== LIVE VERIFIED ROUTE ==========")

    start_name, target_name, start, target = get_route_inputs()

    if start is None:
        return 1

    scenario = get_current_scenario()

    if not validate_live_traffic():
        save_route_history(
            start_name,
            target_name,
            scenario,
            "NOT_CALCULATED",
            "",
            "LIVE_VALIDATION_FAILED"
        )
        return 1

    return run_ai_dijkstra(start, target)


# =====================================================
# TRAFFIC SIGNAL OPTIMIZATION - STAGE 5
# =====================================================

def run_traffic_signal_optimizer():
    path = os.path.join(
        BASE_DIR,
        "ai_engine",
        "traffic_signal_optimizer.py"
    )

    if not os.path.exists(path):
        print("Trafik sinyal optimizasyon modulu bulunamadi:", path)
        return 1

    return run_module(
        "SMARTFLOW AI - TRAFIK ISIGI OPTIMIZASYONU",
        [sys.executable, "-u", path]
    )


# =====================================================
# FULL SYSTEM STATUS - STAGE 6
# =====================================================

def run_full_system_check():
    print("\n========== SMARTFLOW AI SYSTEM STATUS ==========")

    modules = [
        "ai_engine/live_prediction.py",
        "ai_engine/traffic_decision_engine.py",
        "ai_engine/live_traffic_feed.py",
        "ai_engine/traffic_signal_optimizer.py",
        "route_engine/ai_route_optimizer.py",
        "route_engine/dijkstra.cpp",
        "data/extended_traffic.csv",
        "data/ai_prediction.txt",
        "data/sensor_fusion.json",
        "data/live_traffic.json",
        "data/traffic_decisions.json",
        "data/traffic_signal_plan.json"
    ]

    missing = []

    for module in modules:
        path = os.path.join(BASE_DIR, module)
        status = "OK" if os.path.isfile(path) else "MISSING"

        print(f"{module:<45} {status}")

        if status == "MISSING":
            missing.append(module)

    print(
        "\nDosya kontrolu:",
        len(modules) - len(missing),
        "/",
        len(modules)
    )

    if missing:
        print("Eksik dosyalar:")

        for item in missing:
            print("-", item)

    else:
        print("Tum kontrol edilen dosyalar mevcut.")

    print("\nSYSTEM CHECK COMPLETED")


# =====================================================
# MAIN MENU HELPERS
# =====================================================

def show_main_menu():
    print("\n")
    print("=" * 55)
    print("             SMARTFLOW AI")
    print("       AI TRAFFIC CONTROL CENTER")
    print("=" * 55)

    print("\n[1] AI TRAFFIC ANALYSIS")
    print("[2] INTELLIGENT DECISION CENTER")
    print("[3] AI ROUTE OPTIMIZATION")
    print("[4] LIVE TRAFFIC CENTER")
    print("[5] TRAFFIC SIMULATION")
    print("[6] GRAPH ALGORITHM LAB")
    print("[7] ALGORITHM BENCHMARK")
    print("[8] PYTHON + MIPS INTEGRATION")
    print("[9] ROUTE HISTORY")
    print("[10] SYSTEM CHECK")
    print("[11] TRAFFIC SIGNAL OPTIMIZATION")
    print("[12] FULL SYSTEM STATUS")
    print("[0] EXIT")


def run_existing_module(title, relative_path):
    path = os.path.join(BASE_DIR, relative_path)

    if os.path.exists(path):
        return run_module(
            title,
            [sys.executable, "-u", path]
        )

    print("Modul bulunamadi:", path)
    return 1


def handle_ai_analysis():
    print("\n--- AI TRAFFIC ANALYSIS ---")
    print("[1] Trafik verisi analizi")
    print("[2] Gradient Boosting / Canli AI tahmini")
    print("[3] Decision Tree siniflandirmasi")
    print("[4] Anomali tespiti")
    print("[0] Geri")

    sub = input("Secim: ").strip()

    modules = {
        "1": ("TRAFIK VERISI ANALIZI", "real_data_analyzer.py"),
        "2": ("CANLI AI TAHMINI", "live_prediction.py"),
        "4": ("ANOMALI TESPITI", "anomaly_detector.py")
    }

    if sub == "3":
        print(
            "Decision Tree modulu bu ana menuden "
            "bagimsiz calistirilabilir."
        )

        path = os.path.join(
            BASE_DIR,
            "ai_engine",
            "decision_tree.py"
        )

        if os.path.exists(path):
            run_module(
                "DECISION TREE AI",
                [sys.executable, "-u", path]
            )
        else:
            print("Ayrica bir decision_tree.py dosyasi bulunamadi.")

        return

    if sub in modules:
        title, filename = modules[sub]
        run_existing_module(
            title,
            os.path.join("ai_engine", filename)
        )


def handle_decision_center():
    run_existing_module(
        "AKILLI KARAR MOTORU",
        "ai_engine/traffic_decision_engine.py"
    )


def handle_ai_route_optimization():
    run_existing_module(
        "AI ROTA OPTIMIZASYONU",
        "route_engine/ai_route_optimizer.py"
    )


def handle_traffic_simulation():
    run_existing_module(
        "TRAFIK SENARYO SIMULASYONU",
        "ai_engine/traffic_scenario.py"
    )


def run_traffic_sorting_benchmark():
    source = os.path.join(
        BASE_DIR,
        "route_engine",
        "traffic_sorting.cpp"
    )

    executable = os.path.join(
        BASE_DIR,
        "route_engine",
        "traffic_sorting.exe"
    )

    if not os.path.exists(source):
        print("traffic_sorting.cpp bulunamadi:", source)
        return

    try:
        result = run_captured([
            "g++",
            "-std=c++17",
            source,
            "-o",
            executable
        ])

        if result.returncode == 0 and os.path.exists(executable):
            run_module(
                "C++ TRAFIK SIRALAMA BENCHMARK",
                [executable]
            )
        else:
            print(result.stderr or "Derleme basarisiz.")

    except Exception as error:
        print("Benchmark derleme hatasi:", error)


def handle_mips_integration():
    run_existing_module(
        "PYTHON AI + MIPS ASSEMBLY",
        "ai_engine/assembly_bridge.py"
    )


def print_route_record(index, record):
    print(f"KAYIT #{index}")
    print("-" * 60)
    print("Tarih       :", record.get("Tarih", "-"))
    print("Baslangic   :", record.get("Baslangic", "-"))
    print("Hedef       :", record.get("Hedef", "-"))
    print("Senaryo     :", record.get("Senaryo", "-"))
    print("Bulunan rota:", record.get("Bulunan_Rota", "-"))
    print("Maliyet     :", record.get("Toplam_Maliyet", "-"))
    print("Durum       :", record.get("Durum", "-"))
    print("-" * 60)


def show_route_history():
    print("\n" + "=" * 90)
    print("             SMARTFLOW AI - ROUTE HISTORY")
    print("=" * 90)

    if not os.path.exists(HISTORY_FILE):
        print("Henuz rota gecmisi olusturulmamis.")
        print("=" * 90)
        return

    try:
        with open(
            HISTORY_FILE,
            "r",
            newline="",
            encoding="utf-8-sig"
        ) as file:
            reader = csv.DictReader(file, delimiter=";")
            records = list(reader)

        if records:
            print(f"\nToplam rota kaydi: {len(records)}\n")

            for index, record in enumerate(records, 1):
                print_route_record(index, record)
        else:
            print("Henuz rota kaydi bulunmuyor.")

    except (OSError, csv.Error) as error:
        print("Rota gecmisi okunamadi:", error)

    print("=" * 90)


def handle_system_check():
    run_existing_module(
        "SYSTEM CHECK",
        "system_check.py"
    )


def handle_full_system_status():
    run_full_system_check()


def handle_menu_choice(choice):
    handlers = {
        "1": handle_ai_analysis,
        "2": handle_decision_center,
        "3": handle_ai_route_optimization,
        "4": run_live_verified_dijkstra,
        "5": handle_traffic_simulation,
        "6": run_graph_lab,
        "7": run_traffic_sorting_benchmark,
        "8": handle_mips_integration,
        "9": show_route_history,
        "10": handle_system_check,
        "11": run_traffic_signal_optimizer,
        "12": handle_full_system_status
    }

    handler = handlers.get(choice)

    if handler:
        handler()
    else:
        print("Gecersiz secim!")


def wait_for_menu_return():
    try:
        input("\nAna menuye donmek icin Enter'a basin...")
    except (EOFError, KeyboardInterrupt):
        print("\nProgram sonlandirildi.")
        return False

    return True


# =====================================================
# MAIN MENU
# =====================================================

def main():
    while True:
        show_main_menu()

        try:
            choice = input("\nIslem seciniz: ").strip()

        except (EOFError, KeyboardInterrupt):
            print("\nProgram sonlandirildi.")
            return

        if choice == "0":
            print("SMARTFLOW AI kapatiliyor...")
            break

        handle_menu_choice(choice)

        if not wait_for_menu_return():
            return


# =====================================================
# ENTRY POINT
# =====================================================

if __name__ == "__main__":
    if len(sys.argv) >= 2 and sys.argv[1] == "--route":
        start = sys.argv[2] if len(sys.argv) > 2 else "A"
        target = sys.argv[3] if len(sys.argv) > 3 else "E"

        sys.exit(run_ai_dijkstra(start, target))

    main()
