
#include <iostream>
#include <vector>
#include <queue>
#include <algorithm>
#include <string>

using namespace std;

const int N = 5;

const char nodes[N] = {'A', 'B', 'C', 'D', 'E'};

vector<int> graph[N];

int getIndex(char node) {
    for (int i = 0; i < N; i++) {
        if (nodes[i] == node) return i;
    }
    return -1;
}

void addEdge(char a, char b) {
    int u = getIndex(a);
    int v = getIndex(b);

    graph[u].push_back(v);
    graph[v].push_back(u);
}

void initializeGraph() {
    for (int i = 0; i < N; i++) {
        graph[i].clear();
    }

    addEdge('A', 'B');
    addEdge('A', 'C');
    addEdge('B', 'D');
    addEdge('C', 'D');
    addEdge('B', 'C');
    addEdge('D', 'E');
    addEdge('C', 'E');

    for (int i = 0; i < N; i++) {
        sort(graph[i].begin(), graph[i].end());
    }
}

void BFS(char start) {
    int source = getIndex(start);

    if (source == -1) {
        cout << "Gecersiz baslangic noktasi!\n";
        return;
    }

    vector<bool> visited(N, false);
    queue<int> q;

    visited[source] = true;
    q.push(source);

    cout << "\nBFS Traversal: ";

    while (!q.empty()) {
        int current = q.front();
        q.pop();

        cout << nodes[current] << " ";

        for (int neighbor : graph[current]) {
            if (!visited[neighbor]) {
                visited[neighbor] = true;
                q.push(neighbor);
            }
        }
    }

    cout << "\n";
}

void DFSRecursive(int current, vector<bool>& visited) {
    visited[current] = true;

    cout << nodes[current] << " ";

    for (int neighbor : graph[current]) {
        if (!visited[neighbor]) {
            DFSRecursive(neighbor, visited);
        }
    }
}

void DFS(char start) {
    int source = getIndex(start);

    if (source == -1) {
        cout << "Gecersiz baslangic noktasi!\n";
        return;
    }

    vector<bool> visited(N, false);

    cout << "\nDFS Traversal: ";

    DFSRecursive(source, visited);

    cout << "\n";
}

void graphStatistics() {
    int edgeCount = 0;

    cout << "\n========== GRAPH STATISTICS ==========\n";

    cout << "\nKavsak Baglanti Dereceleri:\n";

    for (int i = 0; i < N; i++) {
        int degree = (int)graph[i].size();

        edgeCount += degree;

        cout << nodes[i]
             << " -> Degree: "
             << degree
             << " | Connections: ";

        for (int neighbor : graph[i]) {
            cout << nodes[neighbor] << " ";
        }

        cout << "\n";
    }

    edgeCount /= 2;

    vector<bool> visited(N, false);
    int components = 0;

    for (int i = 0; i < N; i++) {
        if (!visited[i]) {
            components++;

            queue<int> q;
            q.push(i);
            visited[i] = true;

            while (!q.empty()) {
                int current = q.front();
                q.pop();

                for (int neighbor : graph[current]) {
                    if (!visited[neighbor]) {
                        visited[neighbor] = true;
                        q.push(neighbor);
                    }
                }
            }
        }
    }

    cout << "\nTotal Nodes: " << N;
    cout << "\nTotal Edges: " << edgeCount;
    cout << "\nConnected Components: " << components;

    cout << "\nGraph Status: "
         << (components == 1 ? "CONNECTED" : "DISCONNECTED");

    cout << "\n======================================\n";
}

int main() {
    initializeGraph();

    int choice;
    char start;

    while (true) {
        cout << "\n========== SMARTFLOW GRAPH ENGINE ==========\n";
        cout << "1. BFS Traversal\n";
        cout << "2. DFS Traversal\n";
        cout << "3. Graph Statistics\n";
        cout << "4. Run All Algorithms\n";
        cout << "0. Exit\n";
        cout << "Selection: ";

        if (!(cin >> choice)) {
            cin.clear();
            cin.ignore(10000, '\n');
            cout << "Invalid input!\n";
            continue;
        }

        if (choice == 0) {
            cout << "Graph Engine closed.\n";
            break;
        }

        if (choice == 3) {
            graphStatistics();
            continue;
        }

        if (choice < 0 || choice > 4) {
            cout << "Invalid selection!\n";
            continue;
        }

        cout << "Starting intersection (A-E): ";
        cin >> start;

        start = (char)toupper((unsigned char)start);

        if (getIndex(start) == -1) {
            cout << "Invalid intersection!\n";
            continue;
        }

        if (choice == 1) {
            BFS(start);
        }
        else if (choice == 2) {
            DFS(start);
        }
        else if (choice == 4) {
            BFS(start);
            DFS(start);
            graphStatistics();
        }
    }

    return 0;
}
