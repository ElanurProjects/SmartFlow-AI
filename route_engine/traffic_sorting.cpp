
#include <iostream>
#include <vector>
#include <string>
#include <iomanip>
#include <chrono>
#include <random>
#include <algorithm>
#include <fstream>
#include <sstream>

using namespace std;
using namespace chrono;

struct TrafficData {
    string road;
    double risk;
};

struct SortMetrics {
    long long comparisons = 0;
    long long swaps = 0;
    double elapsedMicroseconds = 0;
    bool correct = false;
};

// QUICK SORT - DESCENDING
void quickSort(vector<TrafficData>& data, int low, int high,
               SortMetrics& m) {
    if (low >= high) return;

    int i = low;
    int j = high;
    double pivot = data[(low + high) / 2].risk;

    while (i <= j) {
        while (i <= high) {
            m.comparisons++;
            if (data[i].risk > pivot) i++;
            else break;
        }

        while (j >= low) {
            m.comparisons++;
            if (data[j].risk < pivot) j--;
            else break;
        }

        if (i <= j) {
            if (i != j) {
                swap(data[i], data[j]);
                m.swaps++;
            }
            i++;
            j--;
        }
    }

    if (low < j) quickSort(data, low, j, m);
    if (i < high) quickSort(data, i, high, m);
}

// HEAP SORT - DESCENDING
void heapify(vector<TrafficData>& data, int n, int root,
             SortMetrics& m) {
    int smallest = root;
    int left = 2 * root + 1;
    int right = 2 * root + 2;

    if (left < n) {
        m.comparisons++;
        if (data[left].risk < data[smallest].risk)
            smallest = left;
    }

    if (right < n) {
        m.comparisons++;
        if (data[right].risk < data[smallest].risk)
            smallest = right;
    }

    if (smallest != root) {
        swap(data[root], data[smallest]);
        m.swaps++;
        heapify(data, n, smallest, m);
    }
}

void heapSort(vector<TrafficData>& data, SortMetrics& m) {
    int n = static_cast<int>(data.size());

    for (int i = n / 2 - 1; i >= 0; i--)
        heapify(data, n, i, m);

    for (int i = n - 1; i > 0; i--) {
        swap(data[0], data[i]);
        m.swaps++;
        heapify(data, i, 0, m);
    }
}

// SELECTION SORT - DESCENDING
void selectionSort(vector<TrafficData>& data, SortMetrics& m) {
    int n = static_cast<int>(data.size());

    for (int i = 0; i < n - 1; i++) {
        int maxIndex = i;

        for (int j = i + 1; j < n; j++) {
            m.comparisons++;
            if (data[j].risk > data[maxIndex].risk)
                maxIndex = j;
        }

        if (maxIndex != i) {
            swap(data[i], data[maxIndex]);
            m.swaps++;
        }
    }
}

bool isSortedDescending(const vector<TrafficData>& data) {
    for (size_t i = 1; i < data.size(); i++) {
        if (data[i - 1].risk < data[i].risk)
            return false;
    }
    return true;
}

template <typename Function>
SortMetrics benchmark(vector<TrafficData> data,
                      Function sortingFunction) {
    SortMetrics m;

    auto start = steady_clock::now();
    sortingFunction(data, m);
    auto finish = steady_clock::now();

    m.elapsedMicroseconds =
        duration<double, micro>(finish - start).count();

    m.correct = isSortedDescending(data);
    return m;
}

vector<TrafficData> generateData(int size) {
    vector<TrafficData> data;
    data.reserve(size);

    mt19937 generator(42);
    uniform_real_distribution<double> distribution(0.0, 100.0);

    for (int i = 0; i < size; i++) {
        data.push_back({
            "TEST-" + to_string(i + 1),
            distribution(generator)
        });
    }

    return data;
}

void printResult(const string& name, int size,
                 const SortMetrics& m) {
    cout << left
         << setw(17) << name
         << setw(12) << size
         << setw(16) << m.comparisons
         << setw(12) << m.swaps
         << setw(17) << fixed << setprecision(2)
         << m.elapsedMicroseconds
         << (m.correct ? "PASS" : "FAIL")
         << "\n";
}

// LIVE TRAFFIC INPUT: ROAD<TAB>RISK
bool readLiveData(const string& path,
                  vector<TrafficData>& data) {
    ifstream file(path);

    if (!file.is_open())
        return false;

    string line;

    while (getline(file, line)) {
        if (line.empty()) continue;

        stringstream stream(line);
        string road;
        string riskText;

        if (!getline(stream, road, '\t'))
            continue;

        if (!getline(stream, riskText))
            continue;

        try {
            double risk = stod(riskText);

            if (road.empty())
                continue;

            risk = max(0.0, min(100.0, risk));

            data.push_back({road, risk});
        }
        catch (...) {
            continue;
        }
    }

    return !data.empty();
}

// C++ LIVE SORTING MODE
int runLiveSorting(const string& inputPath) {
    vector<TrafficData> data;

    if (!readLiveData(inputPath, data)) {
        cerr << "ERROR: Live traffic input is empty or invalid.\n";
        return 2;
    }

    SortMetrics metrics;

    auto start = steady_clock::now();

    quickSort(
        data,
        0,
        static_cast<int>(data.size()) - 1,
        metrics
    );

    auto finish = steady_clock::now();

    metrics.elapsedMicroseconds =
        duration<double, micro>(finish - start).count();

    metrics.correct = isSortedDescending(data);

    if (!metrics.correct) {
        cerr << "ERROR: Live sorting validation failed.\n";
        return 3;
    }

    cout << "LIVE_SORT_BEGIN\n";
    cout << "ROAD\tRISK\n";

    for (const auto& item : data) {
        cout << item.road << "\t"
             << fixed << setprecision(2)
             << item.risk << "\n";
    }

    cout << "LIVE_SORT_END\n";
    cout << "RECORDS=" << data.size() << "\n";
    cout << "COMPARISONS=" << metrics.comparisons << "\n";
    cout << "SWAPS=" << metrics.swaps << "\n";
    cout << "TIME_US=" << fixed << setprecision(2)
         << metrics.elapsedMicroseconds << "\n";
    cout << "VALIDATION=PASS\n";

    return 0;
}

int main(int argc, char* argv[]) {

    // LIVE SORTING MODE
    if (argc == 3 && string(argv[1]) == "--live") {
        return runLiveSorting(argv[2]);
    }

    // BENCHMARK MODE
    vector<int> testSizes = {
        100, 1000, 5000, 10000
    };

    cout << "===============================================\n";
    cout << " SMARTFLOW AI - ALGORITHM BENCHMARK LAB\n";
    cout << "===============================================\n";

    cout << "\nDATASET INFORMATION\n";
    cout << "Real traffic network: R1-R7\n";
    cout << "Benchmark records: Synthetic TEST records\n";
    cout << "Benchmark IDs: TEST-0001, TEST-0002, ...\n";
    cout << "\nAll algorithms use identical input datasets.\n";
    cout << "Sorting order: DESCENDING (highest risk first)\n";
    cout << "Risk range: 0-100\n\n";

    cout << left
         << setw(17) << "Algorithm"
         << setw(12) << "Data Size"
         << setw(16) << "Comparisons"
         << setw(12) << "Swaps"
         << setw(17) << "Time (us)"
         << "Validation\n";

    cout << string(85, '-') << "\n";

    for (int size : testSizes) {
        vector<TrafficData> original = generateData(size);

        SortMetrics quick = benchmark(
            original,
            [](vector<TrafficData>& data, SortMetrics& m) {
                quickSort(
                    data, 0,
                    static_cast<int>(data.size()) - 1,
                    m
                );
            }
        );

        SortMetrics heap = benchmark(
            original,
            [](vector<TrafficData>& data, SortMetrics& m) {
                heapSort(data, m);
            }
        );

        SortMetrics selection = benchmark(
            original,
            [](vector<TrafficData>& data, SortMetrics& m) {
                selectionSort(data, m);
            }
        );

        printResult("Quick Sort", size, quick);
        printResult("Heap Sort", size, heap);
        printResult("Selection Sort", size, selection);

        cout << string(85, '-') << "\n";
    }

    cout << "\nBENCHMARK COMPLETED.\n";
    cout << "PASS = Correct descending order.\n";
    cout << "FAIL = Sorting validation failed.\n";
    cout << "NOTE = Benchmark records are synthetic test data.\n";

    return 0;
}
