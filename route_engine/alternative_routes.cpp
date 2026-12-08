
#include <iostream>
#include <vector>
#include <queue>
#include <string>
#include <algorithm>
#include <iomanip>

using namespace std;

struct Road {
    int destination;
    double cost;
};

struct PathCompare {
    bool operator()(const pair<double, vector<int>>& a,
                    const pair<double, vector<int>>& b) const {
        return a.first > b.first;
    }
};

int main() {
    vector<string> intersections = {"A", "B", "C", "D", "E"};
    vector<vector<Road>> graph(5);

    auto addRoad = [&](int u, int v, double distance, double risk) {
        double cost = distance + risk * 0.5;
        graph[u].push_back({v, cost});
        graph[v].push_back({u, cost});
    };

    addRoad(0, 1, 5, 20);
    addRoad(0, 2, 8, 86);
    addRoad(1, 2, 3, 57.67);
    addRoad(1, 3, 7, 15);
    addRoad(2, 3, 4, 90);
    addRoad(2, 4, 6, 70);
    addRoad(3, 4, 3, 57.67);

    string start, destination;

    cout << "SMARTFLOW AI - ALTERNATIF ROTA SISTEMI\n";
    cout << "Baslangic kavsagi (A-E): ";
    cin >> start;

    cout << "Hedef kavsak (A-E): ";
    cin >> destination;

    int source = -1, target = -1;

    for (int i = 0; i < 5; i++) {
        if (intersections[i] == start) source = i;
        if (intersections[i] == destination) target = i;
    }

    if (source == -1 || target == -1) {
        cout << "Gecersiz kavsak!\n";
        return 0;
    }

    priority_queue<
        pair<double, vector<int>>,
        vector<pair<double, vector<int>>>,
        PathCompare
    > paths;

    paths.push({0, {source}});

    int found = 0;

    cout << "\nEN UYGUN 3 ALTERNATIF ROTA\n";

    while (!paths.empty() && found < 3) {
        auto current = paths.top();
        paths.pop();

        double cost = current.first;
        vector<int> path = current.second;

        int last = path.back();

        if (last == target) {
            found++;

            cout << "\n" << found << ". Rota: ";

            for (int i = 0; i < path.size(); i++) {
                cout << intersections[path[i]];
                if (i + 1 < path.size()) cout << " -> ";
            }

            cout << fixed << setprecision(2);
            cout << "\nToplam maliyet: " << cost << "\n";
            continue;
        }

        for (const Road& road : graph[last]) {
            if (find(path.begin(), path.end(), road.destination) == path.end()) {
                vector<int> newPath = path;
                newPath.push_back(road.destination);

                paths.push({cost + road.cost, newPath});
            }
        }
    }

    if (found == 0)
        cout << "Rota bulunamadi!\n";

    return 0;
}
