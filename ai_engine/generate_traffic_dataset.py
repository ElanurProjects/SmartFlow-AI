
import csv
import random
import os

random.seed(42)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_PATH = os.path.join(BASE_DIR, "data", "extended_traffic.csv")

roads = {
    "R1": {"capacity": 500, "speed": 55, "rush": 18},
    "R2": {"capacity": 650, "speed": 70, "rush": 10},
    "R3": {"capacity": 400, "speed": 40, "rush": 25},
    "R4": {"capacity": 700, "speed": 75, "rush": 8},
    "R5": {"capacity": 450, "speed": 45, "rush": 20},
    "R6": {"capacity": 550, "speed": 60, "rush": 15},
    "R7": {"capacity": 350, "speed": 35, "rush": 28}
}


def calculate_density(vehicles, speed, hour, road):
    road_info = roads[road]

    density = (vehicles / road_info["capacity"]) * 65
    density += max(0, road_info["speed"] - speed) * 0.25

    if 7 <= hour <= 9 or 16 <= hour <= 19:
        density += road_info["rush"]

    density += random.uniform(-4, 4)

    return round(max(0, min(100, density)), 2)


os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)

with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file, delimiter=";")

    writer.writerow([
        "road_id",
        "vehicle_count",
        "average_speed",
        "hour",
        "density"
    ])

    for _ in range(2000):
        road = random.choice(list(roads.keys()))
        vehicles = random.randint(20, roads[road]["capacity"])
        speed = random.randint(10, 100)
        hour = random.randint(0, 23)

        density = calculate_density(
            vehicles, speed, hour, road
        )

        writer.writerow([
            road, vehicles, speed, hour, density
        ])

print("2000 trafik kaydi olusturuldu.")
