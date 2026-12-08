
import csv
import heapq

def load_traffic_risks():
    risks = {}

    with open("data/real_traffic.csv", encoding="utf-8-sig") as file:
        lines = (line for line in file if line.strip())
        reader = csv.DictReader(lines, delimiter=";")

        for row in reader:
            road = row["road_id"]
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])

            vehicle_risk = min(vehicles / 6, 50)
            speed_risk = max(0, (60 - speed) * 0.8)

            risks[road] = min(vehicle_risk + speed_risk, 100)

    return risks


def build_graph(risks):
    graph = {}

    roads = [
        ("A", "B", 5, "R1"),
        ("A", "C", 8, "R3"),
        ("B", "C", 3, "R2"),
        ("B", "D", 7, "R4"),
        ("C", "D", 4, "R5"),
        ("C", "E", 6, "R6"),
        ("D", "E", 3, "R2")
    ]

    for start, end, distance, road_id in roads:
        risk = risks.get(road_id, 0)
        cost = distance + risk * 0.5

        graph.setdefault(start, {})[end] = cost
        graph.setdefault(end, {})[start] = cost

    return graph


def find_route(graph, start, destination):
    if start not in graph or destination not in graph:
        return None, float("inf")

    distances = {node: float("inf") for node in graph}
    previous = {}

    distances[start] = 0
    queue = [(0, start)]

    while queue:
        current_cost, current_node = heapq.heappop(queue)

        if current_cost > distances[current_node]:
            continue

        if current_node == destination:
            break

        for neighbor, weight in graph[current_node].items():
            new_cost = current_cost + weight

            if new_cost < distances[neighbor]:
                distances[neighbor] = new_cost
                previous[neighbor] = current_node
                heapq.heappush(queue, (new_cost, neighbor))

    if distances[destination] == float("inf"):
        return None, float("inf")

    path = []
    node = destination

    while node != start:
        path.append(node)
        node = previous[node]

    path.append(start)

    return path[::-1], distances[destination]


def main():
    risks = load_traffic_risks()
    graph = build_graph(risks)

    print("\n========== SMARTFLOW AI ROTA OPTIMIZASYONU ==========")

    print("\nMevcut trafik riskleri:")
    for road, risk in risks.items():
        print(f"{road}: {risk:.2f}/100")

    start = input("\nBaslangic noktasi (A-E): ").strip().upper()
    destination = input("Hedef noktasi (A-E): ").strip().upper()

    path, cost = find_route(graph, start, destination)

    if path:
        print("\n========== OPTIMIZASYON SONUCU ==========")
        print("Baslangic:", start)
        print("Hedef:", destination)
        print("En uygun rota:", " -> ".join(path))
        print(f"Toplam rota maliyeti: {cost:.2f}")
    else:
        print("\nGecerli bir rota bulunamadi!")


if __name__ == "__main__":
    main()
