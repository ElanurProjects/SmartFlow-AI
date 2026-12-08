
import heapq

# Trafik senaryolarina gore ornek riskler
scenarios = {
    "NORMAL": {
        "R1": 20, "R2": 25, "R3": 30,
        "R4": 15, "R5": 35, "R6": 20
    },
    "YOGUN": {
        "R1": 45, "R2": 65, "R3": 75,
        "R4": 30, "R5": 80, "R6": 55
    },
    "KRITIK": {
        "R1": 90, "R2": 85, "R3": 100,
        "R4": 25, "R5": 100, "R6": 75
    }
}

roads = [
    ("A", "B", 5, "R1"),
    ("A", "C", 8, "R3"),
    ("B", "C", 3, "R2"),
    ("B", "D", 7, "R4"),
    ("C", "D", 4, "R5"),
    ("C", "E", 6, "R6"),
    ("D", "E", 3, "R2")
]


def build_graph(risks):
    graph = {}

    for start, end, distance, road in roads:
        risk = risks[road]
        cost = distance + risk * 0.5

        graph.setdefault(start, []).append((end, cost))
        graph.setdefault(end, []).append((start, cost))

    return graph


def find_route(graph, start, destination):
    queue = [(0, [start])]
    visited = {}

    while queue:
        cost, path = heapq.heappop(queue)
        current = path[-1]

        if current == destination:
            return path, cost

        if cost >= visited.get(current, float("inf")):
            continue

        visited[current] = cost

        for neighbor, weight in graph[current]:
            if neighbor not in path:
                heapq.heappush(
                    queue,
                    (cost + weight, path + [neighbor])
                )

    return None, float("inf")


def main():
    print("\n========== SMARTFLOW AI ==========")
    print("SENARYO TABANLI ROTA OPTIMIZASYONU")

    print("\n1 - NORMAL TRAFIK")
    print("2 - YOGUN TRAFIK")
    print("3 - KRITIK TRAFIK")

    choice = input("\nSenaryo sec: ").strip()

    scenario_names = {
        "1": "NORMAL",
        "2": "YOGUN",
        "3": "KRITIK"
    }

    if choice not in scenario_names:
        print("Gecersiz secim!")
        return

    scenario = scenario_names[choice]
    graph = build_graph(scenarios[scenario])

    start = input("Baslangic noktasi (A-E): ").strip().upper()
    destination = input("Hedef noktasi (A-E): ").strip().upper()

    if start not in graph or destination not in graph:
        print("Gecersiz nokta!")
        return

    path, cost = find_route(graph, start, destination)

    print("\n========== ANALIZ SONUCU ==========")
    print("Secilen senaryo:", scenario)
    print("En uygun rota:", " -> ".join(path))
    print(f"Toplam maliyet: {cost:.2f}")


if __name__ == "__main__":
    main()
