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


def load_risks():
    risks = {}

    with open("data/traffic.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            vehicles = int(row["vehicle_count"])
            speed = float(row["average_speed"])

            vehicle_risk = _vehicle_risk_score(vehicles)
            speed_risk = _speed_risk_score(speed)

            risks[row["road_id"]] = min(vehicle_risk + speed_risk, 100)

    return risks


def load_network(risks):
    graph = {}

    with open("data/road_network.csv", encoding="utf-8") as file:
        for row in csv.DictReader(file):
            start = row["start"]
            end = row["end"]
            distance = float(row["distance"])
            road_id = row["road_id"]

            risk = risks.get(road_id, 0)
            cost = distance + risk * 0.5

            graph.setdefault(start, {})[end] = cost
            graph.setdefault(end, {})[start] = cost

    return graph


def _reconstruct_path(previous, start, destination):
    path = []
    node = destination

    while node != start:
        path.append(node)
        node = previous[node]

    path.append(start)
    return path[::-1]


def find_route(graph, start, destination):
    if start not in graph or destination not in graph:
        return None, float("inf")

    distances = {node: float("inf") for node in graph}
    previous = {}
    distances[start] = 0
    queue = [(0, start)]

    while queue:
        cost, node = heapq.heappop(queue)

        if cost > distances[node]:
            continue

        if node == destination:
            break

        for neighbor, weight in graph[node].items():
            new_cost = cost + weight

            if new_cost < distances[neighbor]:
                distances[neighbor] = new_cost
                previous[neighbor] = node
                heapq.heappush(queue, (new_cost, neighbor))

    if distances[destination] == float("inf"):
        return None, float("inf")

    return _reconstruct_path(previous, start, destination), distances[destination]


if __name__ == "__main__":
    risks = load_risks()
    graph = load_network(risks)

    start = "A"
    destination = "D"

    path, cost = find_route(graph, start, destination)

    print("\n========== SMARTFLOW DINAMIK ROTA ==========")
    print("Baslangic:", start)
    print("Hedef:", destination)
    print("Trafik riskleri:", risks)

    if path:
        print("En uygun rota:", " -> ".join(path))
        print("Toplam maliyet:", cost)
    else:
        print("Rota bulunamadi!")

