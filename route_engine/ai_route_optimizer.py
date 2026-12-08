import csv
import heapq
import numpy as np
from sklearn.ensemble import RandomForestRegressor


def load_data():
    X = []
    y = []

    with open("data/real_traffic.csv", encoding="utf-8-sig") as file:
        lines = (line for line in file if line.strip())
        reader = csv.DictReader(lines, delimiter=";")

        for row in reader:
            X.append([
                int(row["vehicle_count"]),
                float(row["average_speed"]),
                int(row["hour"])
            ])
            y.append(float(row["density"]))

    return np.array(X), np.array(y)


def train_ai():
    X, y = load_data()

    model = RandomForestRegressor(
        n_estimators=100,
        min_samples_leaf=1,
        max_features=1.0,
        random_state=42
    )

    model.fit(X, y)
    return model


def predict_risks(model):
    risks = {}

    with open("data/real_traffic.csv", encoding="utf-8-sig") as file:
        lines = (line for line in file if line.strip())
        reader = csv.DictReader(lines, delimiter=";")

        for row in reader:
            road = row["road_id"]

            values = np.array([[
                int(row["vehicle_count"]),
                float(row["average_speed"]),
                int(row["hour"])
            ]])

            risks[road] = float(model.predict(values)[0])

    return risks


def build_graph(risks):
    roads = [
        ("A", "B", 5, "R1"),
        ("A", "C", 8, "R3"),
        ("B", "C", 3, "R2"),
        ("B", "D", 7, "R4"),
        ("C", "D", 4, "R5"),
        ("C", "E", 6, "R6"),
        ("D", "E", 3, "R2")
    ]

    graph = {}

    for start, end, distance, road_id in roads:
        risk = risks.get(road_id, 0)
        cost = distance + risk * 0.5

        graph.setdefault(start, []).append((end, cost))
        graph.setdefault(end, []).append((start, cost))

    return graph


def find_best_route(graph, start, destination):
    queue = [(0, [start])]
    best_cost = {start: 0}

    while queue:
        cost, path = heapq.heappop(queue)
        current = path[-1]

        if current == destination:
            return path, cost

        if cost > best_cost.get(current, float("inf")):
            continue

        for neighbor, weight in graph[current]:
            new_cost = cost + weight

            if new_cost < best_cost.get(neighbor, float("inf")):
                best_cost[neighbor] = new_cost
                heapq.heappush(
                    queue,
                    (new_cost, path + [neighbor])
                )

    return None, float("inf")


def main():
    print("\n========== SMARTFLOW AI ==========")
    print("Yapay zeka modeli egitiliyor...")

    model = train_ai()
    risks = predict_risks(model)
    graph = build_graph(risks)

    print("Yapay zeka modeli hazir!")

    print("\nYapay zeka trafik tahminleri:")
    for road, risk in risks.items():
        print(f"{road}: {risk:.2f}/100")

    start = input("\nBaslangic noktasi (A-E): ").strip().upper()
    destination = input("Hedef noktasi (A-E): ").strip().upper()

    if start not in graph or destination not in graph:
        print("Gecersiz nokta!")
        return

    path, cost = find_best_route(graph, start, destination)

    if path:
        print("\n========== AI ROTA SONUCU ==========")
        print("En uygun rota:", " -> ".join(path))
        print(f"Toplam maliyet: {cost:.2f}")
    else:
        print("Rota bulunamadi!")


if __name__ == "__main__":
    main()
