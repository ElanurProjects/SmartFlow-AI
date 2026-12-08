
#include <iostream>
#include <vector>
#include <string>
#include <iomanip>

using namespace std;

struct Road {
    string destination;
    double distance;
    double trafficRisk;
    double totalCost;
};

class TrafficGraph {
private:
    vector<string> intersections;
    vector<vector<Road>> adjacencyList;

public:
    void addIntersection(string name) {
        intersections.push_back(name);
        adjacencyList.push_back({});
    }

    int findIntersection(string name) {
        for (int i = 0; i < intersections.size(); i++) {
            if (intersections[i] == name)
                return i;
        }
        return -1;
    }

    void addRoad(string from, string to,
                 double distance, double risk) {

        int u = findIntersection(from);
        int v = findIntersection(to);

        if (u == -1 || v == -1) {
            cout << "Gecersiz yol noktasi!\n";
            return;
        }

        double cost = distance + risk * 0.5;

        adjacencyList[u].push_back({
            to, distance, risk, cost
        });

        adjacencyList[v].push_back({
            from, distance, risk, cost
        });
    }

    void displayGraph() {
        cout << "\n========== SMARTFLOW AI ==========\n";
        cout << "YOL AGI ANALIZI (C++)\n";

        for (int i = 0; i < intersections.size(); i++) {
            cout << "\nKavsak " << intersections[i] << ":\n";

            for (const Road& road : adjacencyList[i]) {
                cout << "  -> " << road.destination
                     << " | Mesafe: " << road.distance
                     << " | Risk: " << road.trafficRisk
                     << " | Maliyet: "
                     << fixed << setprecision(2)
                     << road.totalCost << "\n";
            }
        }
    }
};

int main() {
    TrafficGraph graph;

    graph.addIntersection("A");
    graph.addIntersection("B");
    graph.addIntersection("C");
    graph.addIntersection("D");
    graph.addIntersection("E");

    graph.addRoad("A", "B", 5, 20);
    graph.addRoad("A", "C", 8, 86);
    graph.addRoad("B", "C", 3, 57.67);
    graph.addRoad("B", "D", 7, 15);
    graph.addRoad("C", "D", 4, 90);
    graph.addRoad("C", "E", 6, 70);
    graph.addRoad("D", "E", 3, 57.67);

    graph.displayGraph();

    cout << "\nGraf olusturma islemi tamamlandi!\n";

    return 0;
}
