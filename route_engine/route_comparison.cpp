
#include <iostream>
#include <vector>
#include <string>
#include <queue>
#include <limits>
#include <algorithm>
#include <iomanip>
#include <fstream>
#include <unordered_map>
#include <sstream>

using namespace std;

struct Road {
    int to;
    double distance;
    double risk;
    string id;
};

struct Result {
    vector<int> path;
    double cost;
};

int main() {
    vector<string> nodes = {"A", "B", "C", "D", "E"};
    vector<vector<Road>> graph(5);

    auto addRoad = [&](int u, int v, double distance,
                       double risk, string id) {
        graph[u].push_back({v, distance, risk, id});
        graph[v].push_back({u, distance, risk, id});
    };

    addRoad(0, 1, 5, 20, "R1");
    addRoad(0, 2, 8, 86, "R2");
    addRoad(1, 2, 3, 57.67, "R3");
    addRoad(1, 3, 7, 15, "R4");
    addRoad(2, 3, 4, 90, "R5");
    addRoad(2, 4, 6, 70, "R6");
    addRoad(3, 4, 3, 57.67, "R7");

    unordered_map<string, double> aiPredictions;

    ifstream file("data/ai_prediction.txt");

    if (!file.is_open()) {
        cout << "AI tahmin dosyasi bulunamadi!\n";
        return 1;
    }

    string line;

    while (getline(file, line)) {
        if (line.empty()) continue;

        stringstream ss(line);
        string roadId;
        string predictionText;

        if (!getline(ss, roadId, ';') ||
            !getline(ss, predictionText)) {
            cout << "AI tahmin dosyasi hatali!\n";
            return 1;
        }

        try {
            double prediction = stod(predictionText);

            if (prediction < 0 || prediction > 100) {
                cout << "Gecersiz AI tahmini!\n";
                return 1;
            }

            aiPredictions[roadId] = prediction;
        }
        catch (...) {
            cout << "AI tahmini sayiya donusturulemedi!\n";
            return 1;
        }
    }

    file.close();

    if (aiPredictions.size() < 7) {
        cout << "Yedi yolun AI tahmini eksik!\n";
        return 1;
    }

    auto dijkstra = [&](int source, int target, int mode) {
        int n = nodes.size();

        vector<double> dist(n, numeric_limits<double>::infinity());
        vector<int> parent(n, -1);

        priority_queue<
            pair<double, int>,
            vector<pair<double, int>>,
            greater<pair<double, int>>
        > pq;

        dist[source] = 0;
        pq.push({0, source});

        while (!pq.empty()) {
            auto current = pq.top();
            pq.pop();

            double currentCost = current.first;
            int u = current.second;

            if (currentCost > dist[u]) continue;

            for (const Road& road : graph[u]) {
                double edgeCost = road.distance;

                if (mode == 1) {
                    edgeCost += road.risk * 0.5;
                }
                else if (mode == 2) {
                    double aiRisk = aiPredictions.at(road.id);
                    edgeCost += road.risk * 0.5 + aiRisk * 0.5;
                }

                double newCost = dist[u] + edgeCost;

                if (newCost < dist[road.to]) {
                    dist[road.to] = newCost;
                    parent[road.to] = u;
                    pq.push({newCost, road.to});
                }
            }
        }

        Result result;
        result.cost = dist[target];

        if (dist[target] == numeric_limits<double>::infinity())
            return result;

        for (int v = target; v != -1; v = parent[v])
            result.path.push_back(v);

        reverse(result.path.begin(), result.path.end());

        return result;
    };

    string start, destination;

    cout << "\n========== SMARTFLOW AI ==========\n";
    cout << "UC FARKLI ROTA YONTEMININ KARSILASTIRILMASI\n\n";

    cout << "Baslangic kavsagi (A-E): ";
    cin >> start;

    cout << "Hedef kavsak (A-E): ";
    cin >> destination;

    int source = -1;
    int target = -1;

    for (int i = 0; i < (int)nodes.size(); i++) {
        if (nodes[i] == start) source = i;
        if (nodes[i] == destination) target = i;
    }

    if (source == -1 || target == -1) {
        cout << "Gecersiz kavsak!\n";
        return 1;
    }

    if (source == target) {
        cout << "Baslangic ve hedef ayni kavsak.\n";
        return 0;
    }

    vector<string> methodNames = {
        "1. SADECE MESAFE",
        "2. SABIT TRAFIK RISKI",
        "3. YOL BAZLI AI TAHMINI"
    };

    cout << fixed << setprecision(2);

    for (int mode = 0; mode < 3; mode++) {
        Result result = dijkstra(source, target, mode);

        cout << "\n----------------------------------\n";
        cout << methodNames[mode] << "\n";
        cout << "Rota: ";

        for (int i = 0; i < (int)result.path.size(); i++) {
            cout << nodes[result.path[i]];

            if (i + 1 < (int)result.path.size())
                cout << " -> ";
        }

        cout << "\nToplam maliyet: " << result.cost << "\n";
    }

    cout << "\nKarsilastirma tamamlandi.\n";

    return 0;
}

