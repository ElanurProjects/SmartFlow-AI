
import heapq

class DijkstraRouter:

    def __init__(self, graph):
        self.graph = graph

    def find_route(self, start, destination):
        distances = {node: float("inf") for node in self.graph}
        previous = {}

        distances[start] = 0
        priority_queue = [(0, start)]

        while priority_queue:
            current_cost, current_node = heapq.heappop(priority_queue)

            if current_cost > distances[current_node]:
                continue

            if current_node == destination:
                break

            for neighbor, road_cost in self.graph[current_node].items():
                new_cost = current_cost + road_cost

                if new_cost < distances[neighbor]:
                    distances[neighbor] = new_cost
                    previous[neighbor] = current_node

                    heapq.heappush(
                        priority_queue,
                        (new_cost, neighbor)
                    )

        if distances[destination] == float("inf"):
            return None, float("inf")

        path = []
        current = destination

        while current != start:
            path.append(current)
            current = previous[current]

        path.append(start)
        path.reverse()

        return path, distances[destination]


if __name__ == "__main__":
    graph = {
        "A": {"B": 15, "C": 50.5},
        "B": {"A": 15, "C": 23, "D": 17},
        "C": {"A": 50.5, "B": 23, "D": 54},
        "D": {"B": 17, "C": 54}
    }

    router = DijkstraRouter(graph)

    path, cost = router.find_route("A", "D")

    print("\n========== AKILLI ROTA SONUCU ==========")
    print("Baslangic: A")
    print("Hedef: D")
    print("En uygun rota:", " -> ".join(path))
    print("Toplam maliyet:", cost)
