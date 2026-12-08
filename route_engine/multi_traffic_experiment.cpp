
#include <iostream>
#include <vector>
#include <queue>
#include <string>
#include <unordered_map>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <limits>
#include <algorithm>

using namespace std;

struct Edge {
    int destination;
    double distance;
    double risk;
    string roadId;
};

struct Result {
    vector<int> path;
    double cost;
};

class TrafficGraph {
private:
    vector<vector<Edge>> graph;
    vector<string> nodes = {"A", "B", "C", "D", "E"};

public:
    TrafficGraph() {
        graph.resize(5);

        addEdge(0, 1, 5, 20, "R1");
        addEdge(0, 2, 8, 86, "R2");
        addEdge(1, 2, 3, 57.67, "R3");
        addEdge(1, 3, 7, 15, "R4");
        addEdge(2, 3, 4, 90, "R5");
        addEdge(2, 4, 6, 70, "R6");
        addEdge(3, 4, 3, 57.67, "R7");
    }

    void addEdge(int from, int to, double distance,
                 double risk, string roadId) {
        graph[from].push_back({to, distance, risk, roadId});
        graph[to].push_back({from, distance, risk, roadId});
    }

    Result findRoute(int start, int finish,
                     const unordered_map<string, double>& predictions) {

        vector<double> dist(5, numeric_limits<double>::infinity());
        vector<int> previous(5, -1);

        priority_queue<
            pair<double, int>,
            vector<pair<double, int>>,
            greater<pair<double, int>>
        > pq;

        dist[start] = 0;
        pq.push({0, start});

        while (!pq.empty()) {
            int current = pq.top().second;
            pq.pop();

            for (const Edge& edge : graph[current]) {
                double aiRisk = predictions.at(edge.roadId);

                double cost =
                    edge.distance +
                    edge.risk * 0.5 +
                    aiRisk * 0.5;

                double newCost = dist[current] + cost;

                if (newCost < dist[edge.destination]) {
                    dist[edge.destination] = newCost;
                    previous[edge.destination] = current;
                    pq.push({newCost, edge.destination});
                }
            }
        }

        vector<int> path;

        if (dist[finish] == numeric_limits<double>::infinity())
            return {path, dist[finish]};

        for (int at = finish; at != -1; at = previous[at])
            path.push_back(at);

        reverse(path.begin(), path.end());

        return {path, dist[finish]};
    }

    void printResult(string title, const Result& result) {
        cout << "\n" << title << "\n";
        cout << "Rota: ";

        for (int i = 0; i < (int)result.path.size(); i++) {
            cout << nodes[result.path[i]];
            if (i + 1 < (int)result.path.size())
                cout << " -> ";
        }

        cout << "\nToplam maliyet: "
             << fixed << setprecision(2)
             << result.cost << "\n";
    }
};

int main() {
    unordered_map<string, double> predictions;

    ifstream file("data/ai_prediction.txt");

    if (!file.is_open()) {
        cout << "AI tahmin dosyasi bulunamadi!\n";
        return 1;
    }

    string line;

    while (getline(file, line)) {
        stringstream ss(line);
        string roadId, value;

        if (getline(ss, roadId, ';') && getline(ss, value))
            predictions[roadId] = stod(value);
    }

    file.close();

    if (predictions.size() < 7) {
        cout << "Yeterli AI tahmini bulunamadi!\n";
        return 1;
    }

    int start, finish;

    cout << "\nSMARTFLOW AI - COKLU TRAFIK DENEYI\n";
    cout << "Baslangic kavsagi (A=0, B=1, C=2, D=3, E=4): ";
    cin >> start;

    cout << "Hedef kavsak (A=0, B=1, C=2, D=3, E=4): ";
    cin >> finish;

    if (start < 0 || start > 4 || finish < 0 || finish > 4) {
        cout << "Gecersiz kavsak!\n";
        return 1;
    }

    TrafficGraph system;

    cout << "\n========== NORMAL TRAFIK ==========\n";
    system.printResult(
        "Normal rota",
        system.findRoute(start, finish, predictions)
    );

    auto heavyTraffic = predictions;
    heavyTraffic["R4"] = 100.0;
    heavyTraffic["R6"] = 100.0;

    cout << "\n========== COKLU YOGUNLUK SENARYOSU ==========\n";
    cout << "R4 yogunlugu: 100/100\n";
    cout << "R6 yogunlugu: 100/100\n";

    Result newRoute = system.findRoute(start, finish, heavyTraffic);
    system.printResult("Yeni AI rotasi", newRoute);

    cout << "\n========== DENEY SONUCU ==========\n";

    Result normal = system.findRoute(start, finish, predictions);

    if (normal.path != newRoute.path)
        cout << "Coklu trafik yogunlugunda rota degisti!\n";
    else
        cout << "Bu senaryoda rota degismedi.\n";

    cout << "\nDeney tamamlandi.\n";

    return 0;
}
