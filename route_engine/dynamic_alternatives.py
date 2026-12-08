
import csv
import heapq


def load_risks():
    risks = {}

    with open("data/real_traffic.csv", encoding="utf-8-sig") as file:
        lines = (line for line in file if line.strip())
        reader = csv.DictReader(lines, delimiter=";")

        for row in reader:
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])

            vehicle_risk = min(vehicles / 6, 50)
            speed_risk = max(0, (60 - speed) * 0.8)

            risks[row["road_id"]] = min(
                vehicle_risk + speed_risk, 100
            )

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


def find_alternatives(graph, start, destination, limit=3):
    queue = [(0, [start])]
    results = []

    while queue and len(results) < limit:
        cost, path = heapq.heappop(queue)
        current = path[-1]

        if current == destination:
            results.append((cost, path))
            continue

        for neighbor, weight in graph.get(current, []):
            if neighbor not in path:
                new_path = path + [neighbor]
                heapq.heappush(
                    queue,
                    (cost + weight, new_path)
                )

    return results


def main():
    risks = load_risks()
    graph = build_graph(risks)

    print("\n========== SMARTFLOW AI ==========")
    print("ALTERNATIF ROTA ANALIZI")

    start = input("\nBaslangic noktasi (A-E): ").strip().upper()
    destination = input("Hedef noktasi (A-E): ").strip().upper()

    if start not in graph or destination not in graph:
        print("Gecersiz baslangic veya hedef!")
        return

    alternatives = find_alternatives(
        graph, start, destination
    )

    if not alternatives:
        print("Rota bulunamadi!")
        return

    print("\n========== ROTA KARSILASTIRMASI ==========")

    for index, (cost, path) in enumerate(alternatives, 1):
        print(f"\n{index}. Alternatif")
        print("Rota:", " -> ".join(path))
        print(f"Maliyet: {cost:.2f}")

    print("\nEN IYI ROTA:", " -> ".join(alternatives[0][1]))
    print(f"EN DUSUK MALIYET: {alternatives[0][0]:.2f}")


if __name__ == "__main__":
    main()
