
class TrafficGraph:
    def __init__(self):
        self.graph = {}

    def add_road(self, start, end, distance, risk):
        if start not in self.graph:
            self.graph[start] = {}

        if end not in self.graph:
            self.graph[end] = {}

        # Risk arttikca yol maliyeti artar
        cost = distance + (risk * 0.5)

        self.graph[start][end] = cost
        self.graph[end][start] = cost

    def display(self):
        print("\n========== TRAFIK YOL GRAFIGI ==========")

        for location, roads in self.graph.items():
            print(f"\n{location} noktasina bagli yollar:")

            for destination, cost in roads.items():
                print(f" -> {destination} | Maliyet: {cost}")


if __name__ == "__main__":
    traffic = TrafficGraph()

    traffic.add_road("A", "B", 5, 20)
    traffic.add_road("A", "C", 8, 85)
    traffic.add_road("B", "C", 3, 40)
    traffic.add_road("B", "D", 7, 20)
    traffic.add_road("C", "D", 4, 100)

    traffic.display()
