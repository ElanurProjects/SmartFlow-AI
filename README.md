# SMARTFLOW AI

### AI-Powered Intelligent Traffic Management System

SmartFlow AI is an intelligent traffic management system that combines artificial intelligence, machine learning, computer vision, and graph algorithms to analyze traffic conditions, predict congestion risks, and optimize routes.

Developed using Python, C++, and MIPS Assembly, the project integrates multiple technologies into a PySide6 desktop application.

## Key Features

- **AI-Powered Traffic Prediction:** Gradient Boosting model for traffic analysis and congestion prediction.
- **Traffic Risk Analysis:** Classification of traffic conditions into LOW, MEDIUM, HIGH, and CRITICAL levels.
- **Vehicle Detection:** YOLOv8 and OpenCV-based vehicle detection, tracking, and counting.
- **Intelligent Route Optimization:** C++ implementation of Dijkstra's algorithm with AI-based route costs.
- **Graph Algorithms:** Breadth-First Search (BFS) and Depth-First Search (DFS).
- **Sorting Algorithm Benchmark:** Performance comparison of Quick Sort, Heap Sort, and Selection Sort.
- **Python–MIPS Integration:** Low-level traffic risk processing.
- **Traffic Simulation:** Scenario-based analysis and traffic signal timing recommendations.
- **Desktop Dashboard:** Interactive monitoring interface developed with PySide6.
- **Live Data Integration:** TomTom Traffic API integration with simulated-data fallback.

## Technology Stack

| **Category** | **Technologies** |
|---|---|
| Programming Languages | Python, C++, MIPS Assembly |
| AI & Machine Learning | Scikit-learn, Gradient Boosting |
| Computer Vision | OpenCV, YOLOv8, ByteTrack |
| Desktop UI | PySide6 |
| Algorithms | Dijkstra, BFS, DFS, Quick Sort, Heap Sort, Selection Sort |
| Data Processing | NumPy, Pandas |
| Testing & Code Quality | Pytest, SonarLint |
| Traffic Data | TomTom Traffic API |

## System Architecture

SmartFlow AI uses a modular architecture in which independent processing components exchange traffic data and analysis results.

```text
                 SMARTFLOW AI
                       │
              ┌────────▼────────┐
              │   DATA SOURCES  │
              │                 │
              │ CSV / TomTom API│
              │ Video / JSON    │
              └────────┬────────┘
                       │
              ┌────────▼────────┐
              │    PYTHON AI    │
              │                 │
              │ Gradient Boost. │
              │ Traffic Analysis│
              │ Risk Evaluation │
              └────────┬────────┘
                       │
          ┌────────────┼─────────────┐
          │            │             │
     ┌────▼─────┐ ┌────▼─────┐ ┌─────▼──────┐
     │ COMPUTER │ │  ROUTE   │ │ ASSEMBLY   │
     │  VISION  │ │  ENGINE  │ │ PROCESSING │
     │          │ │          │ │            │
     │ YOLOv8   │ │ C++      │ │ MIPS       │
     │ OpenCV   │ │ Dijkstra │ │ Assembly   │
     │ ByteTrack│ │ Routes   │ │            │
     └────┬─────┘ └────┬─────┘ └─────┬──────┘
          │            │             │
          └────────────┼─────────────┘
                       │
              ┌────────▼────────┐
              │  DATA & RESULTS │
              │                 │
              │ JSON / CSV / TXT│
              │ History / Logs  │
              └────────┬────────┘
                       │
              ┌────────▼────────┐
              │ PySide6 DESKTOP │
              │                 │
              │ Dashboard       │
              │ Analytics       │
              │ Route Monitoring│
              │ Decision Center │
              └─────────────────┘
```

## Model & Test Results

**Gradient Boosting – Local Dataset Evaluation**

| **Metric** | **Result** |
|---|---:|
| R² Score | 0.9505 |
| MAE | 3.5966 |
| RMSE | 4.6173 |
| Test Samples | 400 |

**Code Quality**

- 64 automated tests successfully passed for the traffic decision engine.
- 99% test coverage for `traffic_decision_engine.py`.

*Model metrics are based on the project's local dataset. Test coverage applies only to the specified module.*

## Running the Desktop Demo

Open PowerShell in the main project directory and run the following commands:

```powershell
cd desktop_ui
py main.py
```

**Important:** Run the `cd desktop_ui` command from the main project directory. If you are already inside the `desktop_ui` directory, simply run:

```powershell
py main.py
```

The desktop application will launch after the command is executed successfully.

## Project Scope

SmartFlow AI is an academic software engineering project demonstrating AI-assisted traffic analysis, route optimization, computer vision, and algorithmic processing.

Live data availability depends on API connectivity and valid data responses. Traffic signal optimization provides recommendations; it does not directly control physical traffic lights.

