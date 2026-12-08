import csv
import heapq


def _vehicle_risk_score(vehicles):
    if vehicles >= 500:
        return 50
    if vehicles >= 300:
        return 35
    if vehicles >= 150:
        return 20
    return 10


def _speed_risk_score(speed):
    if speed <= 15:
        return 50
    if speed <= 30:
        return 35
    if speed <= 50:
        return 20
    return 10


def _load_road_risks():
    risks = {}

    with open("data/traffic.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])

            vr = _vehicle_risk_score(vehicles)
            sr = _speed_risk_score(speed)

            risks[row["road_id"]] = min(vr + sr, 100)

    return risks


def _build_road_graph(risks):
    graph = {}

    with open("data/road_network.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            a, b = row["start"], row["end"]
            distance = float(row["distance"])
            risk = risks.get(row["road_id"], 0)
            cost = distance + risk * 0.5

            graph.setdefault(a, {})[b] = cost
            graph.setdefault(b, {})[a] = cost

    return graph


def load_data():
    risks = _load_road_risks()
    return _build_road_graph(risks)


def find_routes(graph, start, destination, limit=3):
    queue = [(0, start, [start])]
    results = []

    while queue and len(results) < limit:
        cost, node, path = heapq.heappop(queue)

        if node == destination:
            results.append((path, cost))
            continue

        for neighbor, weight in graph.get(node, {}).items():
            if neighbor not in path:
                heapq.heappush(
                    queue,
                    (cost + weight, neighbor, path + [neighbor])
                )

    return results


if __name__ == "__main__":
    graph = load_data()
    routes = find_routes(graph, "A", "D")

    print("\n========== ALTERNATIF ROTA ANALIZI ==========")

    if not routes:
        print("Uygun rota bulunamadi.")

    for index, (path, cost) in enumerate(routes, 1):
        print(f"\n{index}. Alternatif rota")
        print("Guzergah:", " -> ".join(path))
        print("Toplam maliyet:", cost)
