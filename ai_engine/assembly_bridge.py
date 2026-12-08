
import os
import re
import shutil
import subprocess
from pathlib import Path


MARS_JAR_NAME = "Mars4_5.jar"


class AssemblyBridge:

    def __init__(self):
        self.base_dir = Path(__file__).resolve().parent.parent
        self.asm_file = self.base_dir / "processor" / "traffic_risk.asm"
        self.prediction_file = self.base_dir / "data" / "ai_prediction.txt"

        self.java_path = shutil.which("java")
        mars_env = os.environ.get("MARS_JAR")

        candidates = []

        if mars_env:
            candidates.append(Path(mars_env))

        candidates.extend([
            Path.home() / "Downloads" / MARS_JAR_NAME,
            Path.home() / "İndirilenler" / MARS_JAR_NAME,
            self.base_dir / MARS_JAR_NAME,
        ])

        self.mars_jar = next(
            (path for path in candidates if path.is_file()),
            None
        )

    def check_environment(self):
        if not self.asm_file.exists():
            return False, "traffic_risk.asm bulunamadi."

        if not self.prediction_file.exists():
            return False, "ai_prediction.txt bulunamadi."

        if self.java_path is None:
            return False, "Java bulunamadi. Java JDK kurup PATH'e ekleyin."

        if self.mars_jar is None:
            return False, (
                f"{MARS_JAR_NAME} bulunamadi. Proje ana klasorune koyun "
                "veya MARS_JAR ortam degiskenini tanimlayin."
            )

        return True, "Java, MARS ve gerekli dosyalar hazir."

    def load_predictions(self):
        predictions = {}

        with open(self.prediction_file, "r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()

                if not line or ";" not in line:
                    continue

                road, value = line.split(";", 1)
                road = road.strip().upper()

                try:
                    risk = float(value.strip().replace(",", "."))
                except ValueError:
                    continue

                if road in [f"R{i}" for i in range(1, 8)] and 0 <= risk <= 100:
                    predictions[road] = risk

        return predictions

    @staticmethod
    def classify_python(risk):
        if risk < 30:
            return "DUSUK"
        if risk < 60:
            return "ORTA"
        if risk < 80:
            return "YUKSEK"
        return "KRITIK"

    def run_single(self, road, risk):
        try:
            risk = float(risk)

            if not 0 <= risk <= 100:
                return {
                    "success": False,
                    "road": road,
                    "risk": risk,
                    "message": "Risk degeri 0-100 araliginda degil."
                }

            command = [
                self.java_path,
                "-jar",
                str(self.mars_jar),
                "nc",
                "sm",
                str(self.asm_file)
            ]

            result = subprocess.run(
                command,
                input=f"{risk:.6f}\n",
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=20,
                cwd=str(self.base_dir)
            )

            output = result.stdout or ""

            if result.returncode != 0 or not output.strip():
                return {
                    "success": False,
                    "road": road,
                    "risk": risk,
                    "message": result.stderr or output or "MARS calistirma hatasi."
                }

            classification_match = re.search(
                r"Risk sinifi:\s*(DUSUK|ORTA|YUKSEK|KRITIK)",
                output
            )

            code_match = re.search(
                r"Assembly sinif kodu:\s*(\d+)",
                output
            )

            if not classification_match:
                return {
                    "success": False,
                    "road": road,
                    "risk": risk,
                    "output": output,
                    "message": "Assembly siniflandirma sonucu okunamadi."
                }

            classification = classification_match.group(1)

            classification_code = (
                int(code_match.group(1)) if code_match else None
            )

            expected_codes = {
                "DUSUK": 1,
                "ORTA": 2,
                "YUKSEK": 3,
                "KRITIK": 4
            }

            expected_class = self.classify_python(risk)

            if classification != expected_class:
                return {
                    "success": False,
                    "road": road,
                    "risk": risk,
                    "output": output,
                    "message": (
                        f"Python-MIPS sinif uyusmazligi. "
                        f"Python: {expected_class}, MIPS: {classification}"
                    )
                }

            if classification_code != expected_codes[classification]:
                return {
                    "success": False,
                    "road": road,
                    "risk": risk,
                    "output": output,
                    "message": "Assembly risk sinif kodu dogrulanamadi."
                }

            return {
                "success": True,
                "road": road,
                "risk": risk,
                "assembly_input": risk,
                "classification": classification,
                "classification_code": classification_code,
                "output": output
            }

        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "road": road,
                "risk": risk,
                "message": "MARS zaman asimina ugradi."
            }

        except FileNotFoundError:
            return {
                "success": False,
                "road": road,
                "risk": risk,
                "message": "Java veya MARS calistirilamadi."
            }

        except Exception as error:
            return {
                "success": False,
                "road": road,
                "risk": risk,
                "message": str(error)
            }

    def run_all_predictions(self):
        ready, message = self.check_environment()

        if not ready:
            return {
                "success": False,
                "message": message,
                "results": []
            }

        try:
            predictions = self.load_predictions()
        except Exception as error:
            return {
                "success": False,
                "message": f"AI tahminleri okunamadi: {error}",
                "results": []
            }

        required_roads = [f"R{i}" for i in range(1, 8)]
        missing_roads = [
            road for road in required_roads
            if road not in predictions
        ]

        if missing_roads:
            return {
                "success": False,
                "message": "Eksik AI tahminleri: " + ", ".join(missing_roads),
                "results": []
            }

        results = []

        for road in required_roads:
            results.append(
                self.run_single(road, predictions[road])
            )

        success_count = sum(
            1 for item in results if item["success"]
        )

        return {
            "success": success_count == 7,
            "message": (
                f"{success_count}/7 yol MIPS Assembly "
                "tarafindan basariyla islendi."
            ),
            "results": results
        }


if __name__ == "__main__":
    bridge = AssemblyBridge()

    print("\n========== SMARTFLOW AI ==========")
    print("PYTHON AI + MIPS ASSEMBLY INTEGRATION")
    print("----------------------------------")

    result = bridge.run_all_predictions()
    print("\n" + result["message"])

    for item in result["results"]:
        print("\n" + "=" * 48)
        print(
            f"{item['road']} | "
            f"Python AI Risk: {item['risk']:.2f}"
        )

        if item["success"]:
            print(f"MIPS Input: {item['assembly_input']:.6f}")
            print(f"MIPS Classification: {item['classification']}")
            print(f"MIPS Classification Code: {item['classification_code']}")
            print("\nREGISTER OUTPUT:")
            print(item["output"])
        else:
            print("ERROR:", item.get("message", "Unknown error"))

    if not result["success"]:
        raise SystemExit(1)

    print("\nMIPS INTEGRATION COMPLETED SUCCESSFULLY.")
