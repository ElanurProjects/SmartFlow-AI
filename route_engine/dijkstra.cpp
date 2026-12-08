
#include <iostream>
#include <vector>
#include <queue>
#include <fstream>
#include <sstream>
#include <string>
#include <map>
#include <algorithm>
#include <iomanip>
#include <limits>
#include <cmath>
#include <iterator>
#include <stdexcept>
#include <cctype>

using namespace std;

struct Edge {
    string to;
    double distance;
    double risk;
    string road;
};

struct Result {
    vector<string> nodes;
    vector<string> roads;
    double distance = 0.0;
    double risk = 0.0;
    double cost = 0.0;
    bool found = false;
};

map<string, vector<Edge>> graph;
map<string, double> risks;

const vector<string> ROAD_IDS = {
    "R1", "R2", "R3", "R4", "R5", "R6", "R7"
};

bool validRisk(double value) {
    return isfinite(value) && value >= 0.0 && value <= 100.0;
}

string trim(const string& value) {
    size_t first = value.find_first_not_of(" \t\r\n");

    if (first == string::npos)
        return "";

    size_t last = value.find_last_not_of(" \t\r\n");

    return value.substr(first, last - first + 1);
}

bool extractNumber(
    const string& content,
    const string& key,
    double& value
) {
    size_t position = content.find("\"" + key + "\"");

    if (position == string::npos)
        return false;

    position = content.find(':', position);

    if (position == string::npos)
        return false;

    position++;

    while (position < content.size() &&
           isspace(static_cast<unsigned char>(content[position]))) {
        position++;
    }

    try {
        size_t consumed = 0;

        double parsed = stod(content.substr(position), &consumed);

        if (consumed == 0 || !validRisk(parsed))
            return false;

        value = parsed;
        return true;
    }
    catch (...) {
        return false;
    }
}

void addEdge(
    const string& a,
    const string& b,
    double distance,
    double risk,
    const string& road
) {
    if (!validRisk(risk))
        risk = 50.0;

    graph[a].push_back({b, distance, risk, road});
    graph[b].push_back({a, distance, risk, road});
}

void loadRisks() {
    risks.clear();

    // Varsayilan risk: veri bulunamazsa guvenli orta deger.
    for (const string& road : ROAD_IDS)
        risks[road] = 50.0;

    // 1. AI tahminlerini oku.
    ifstream predictionFile("data/ai_prediction.txt");

    if (predictionFile.is_open()) {
        string line;

        while (getline(predictionFile, line)) {
            stringstream ss(line);
            string road, value;

            if (getline(ss, road, ';') &&
                getline(ss, value)) {

                road = trim(road);
                value = trim(value);

                try {
                    double parsed = stod(value);

                    if (risks.find(road) != risks.end() &&
                        validRisk(parsed)) {
                        risks[road] = parsed;
                    }
                }
                catch (...) {}
            }
        }
    }

    // 2. Sensor fusion verisi varsa AI riskinin yerine kullan.
    ifstream fusionFile("data/sensor_fusion.json");

    if (!fusionFile.is_open()) {
        cout << "[UYARI] Sensor fusion dosyasi bulunamadi.\n";
        return;
    }

    string content(
        (istreambuf_iterator<char>(fusionFile)),
        istreambuf_iterator<char>()
    );

    int fusionCount = 0;

    for (const string& road : ROAD_IDS) {
        size_t position = content.find("\"" + road + "\"");

        if (position == string::npos)
            continue;

        size_t blockEnd = content.find("}", position);

        if (blockEnd == string::npos)
            continue;

        string block = content.substr(
            position,
            blockEnd - position + 1
        );

        double fusionScore = 0.0;

        if (extractNumber(block, "fusion_score", fusionScore)) {
            risks[road] = fusionScore;
            fusionCount++;
        }
    }

    cout << "[INFO] Sensor fusion risk verisi: "
         << fusionCount << "/7 yol\n";

    if (fusionCount == 0) {
        cout << "[UYARI] Fusion verisi okunamadi. "
             << "AI tahmin riskleri kullanilacak.\n";
    }
}

void buildGraph() {
    graph.clear();

    addEdge("A", "B", 5, risks["R1"], "R1");
    addEdge("A", "C", 8, risks["R2"], "R2");
    addEdge("B", "D", 3, risks["R3"], "R3");
    addEdge("C", "D", 7, risks["R4"], "R4");
    addEdge("B", "C", 4, risks["R5"], "R5");
    addEdge("D", "E", 6, risks["R6"], "R6");
    addEdge("C", "E", 3, risks["R7"], "R7");
}

Result dijkstra(
    const string& start,
    const string& target,
    int mode
) {
    Result result;

    if (graph.find(start) == graph.end() ||
        graph.find(target) == graph.end()) {
        return result;
    }

    map<string, double> dist;
    map<string, string> previous;
    map<string, string> previousRoad;

    for (const auto& node : graph) {
        dist[node.first] = numeric_limits<double>::infinity();
    }

    dist[start] = 0.0;

    using State = pair<double, string>;

    priority_queue<
        State,
        vector<State>,
        greater<State>
    > pq;

    pq.push({0.0, start});

    while (!pq.empty()) {
        auto [currentCost, current] = pq.top();
        pq.pop();

        if (currentCost > dist[current])
            continue;

        if (current == target)
            break;

        for (const Edge& edge : graph[current]) {
            double weight = 0.0;

            if (mode == 0) {
                // En kisa mesafe.
                weight = edge.distance;
            }
            else if (mode == 1) {
                // En dusuk toplam risk.
                weight = edge.risk;
            }
            else {
                // Mesafe + trafik risk dengesi.
                weight = edge.distance *
                         (1.0 + edge.risk / 100.0);
            }

            if (!isfinite(weight) || weight < 0.0)
                continue;

            double newCost = currentCost + weight;

            if (!isfinite(newCost))
                continue;

            if (newCost < dist[edge.to]) {
                dist[edge.to] = newCost;
                previous[edge.to] = current;
                previousRoad[edge.to] = edge.road;

                pq.push({newCost, edge.to});
            }
        }
    }

    if (!isfinite(dist[target]))
        return result;

    result.found = true;
    result.cost = dist[target];

    string current = target;

    while (current != start) {
        result.nodes.push_back(current);

        if (previous.find(current) == previous.end() ||
            previousRoad.find(current) == previousRoad.end()) {
            return Result{};
        }

        result.roads.push_back(previousRoad[current]);
        current = previous[current];
    }

    result.nodes.push_back(start);

    reverse(result.nodes.begin(), result.nodes.end());
    reverse(result.roads.begin(), result.roads.end());

    // Secilen rotanin gercek mesafe ve risk toplamlarini hesapla.
    for (size_t i = 0; i < result.roads.size(); i++) {
        const string& from = result.nodes[i];
        const string& to = result.nodes[i + 1];
        const string& road = result.roads[i];

        bool foundEdge = false;

        for (const Edge& edge : graph[from]) {
            if (edge.to == to && edge.road == road) {
                result.distance += edge.distance;
                result.risk += edge.risk;
                foundEdge = true;
                break;
            }
        }

        if (!foundEdge)
            return Result{};
    }

    return result;
}

void printResult(
    const string& title,
    const Result& result
) {
    cout << "\n" << title << "\n";

    if (!result.found) {
        cout << "Rota bulunamadi.\n";
        return;
    }

    for (size_t i = 0; i < result.nodes.size(); i++) {
        cout << result.nodes[i];

        if (i + 1 < result.nodes.size())
            cout << " -> ";
    }

    cout << "\nYollar: ";

    for (const string& road : result.roads)
        cout << road << " ";

    cout << "\nMesafe: " << result.distance;
    cout << "\nToplam risk: " << result.risk;
    cout << "\nOptimizasyon maliyeti: " << result.cost;
    cout << "\n";
}

int main(int argc, char* argv[]) {
    string start, target;

    if (argc >= 3) {
        start = argv[1];
        target = argv[2];
    }
    else {
        cout << "Baslangic kavsagi: ";
        cin >> start;

        cout << "Hedef kavsak: ";
        cin >> target;
    }

    transform(
        start.begin(), start.end(),
        start.begin(), ::toupper
    );

    transform(
        target.begin(), target.end(),
        target.begin(), ::toupper
    );

    cout << "\nSMARTFLOW AI - ALTERNATIF ROTA ANALIZI\n";
    cout << "AI ve sensor fusion verileri yukleniyor...\n";

    loadRisks();
    buildGraph();

    cout << fixed << setprecision(2);

    cout << "\nYol riskleri:\n";

    for (const string& road : ROAD_IDS) {
        cout << road << " : "
             << risks[road] << "/100\n";
    }

    Result shortest = dijkstra(start, target, 0);
    Result safest = dijkstra(start, target, 1);
    Result optimal = dijkstra(start, target, 2);

    cout << "\n========== ROTA KARSILASTIRMASI ==========\n";

    printResult("1. EN KISA ROTA", shortest);
    printResult("2. EN DUSUK RISKLI ROTA", safest);
    printResult("3. AI OPTIMUM ROTA", optimal);

    cout << "\n========== AI KARARI ==========\n";

    if (optimal.found) {
        cout << "En uygun rota: ";

        for (size_t i = 0; i < optimal.nodes.size(); i++) {
            cout << optimal.nodes[i];

            if (i + 1 < optimal.nodes.size())
                cout << " -> ";
        }

        cout << "\nToplam rota maliyeti: "
             << optimal.cost;

        cout << "\nKullanilan yollar: ";

        for (const string& road : optimal.roads)
            cout << road << " ";

        cout << "\nAI onerisi: Mesafe ve trafik riski dengelendi.\n";
    }
    else {
        cout << "Uygun rota bulunamadi.\n";
    }

    cout << "\n==========================================\n";

    return optimal.found ? 0 : 1;
}




