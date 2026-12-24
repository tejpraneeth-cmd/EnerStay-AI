# EnerStay AI — System Architecture

## 1. High-Level Architecture

EnerStay AI follows a single-source-of-truth Python architecture:

```
+-------------------------------------------------------------------+
|  React 19 + TypeScript + Vite + Tailwind CSS + Apache ECharts     |
|  (9 Lazy-Loaded Pages, Isometric Architectural Room SVGs)         |
+---------------------------------+---------------------------------+
                                  | HTTP/JSON (/api/*)
+---------------------------------v---------------------------------+
|  FastAPI Backend (src/smart_hotel_energy/api/main.py)             |
|  - Serves built frontend/dist at /                                |
|  - Shared Thread-Safe RuntimeService (runtime_service.py)         |
|  - Pydantic Schemas (schemas.py)                                  |
+---------------------------------+---------------------------------+
                                  |
+---------------------------------v---------------------------------+
|  Core Python Simulation & Intelligence Engine (src/smart_hotel_energy) |
|  - Electrical Model (AC single-phase P=V*I*PF, DC P=V*I)          |
|  - Multi-Room Hotel & Occupancy Simulation                        |
|  - Rule-Based Protection & Automation Controller                  |
|  - Energy & Tariff Integration (elapsed simulation time -> kWh)   |
|  - ML Forecasting (HistGradientBoostingRegressor, 20/50/100 rooms)|
|  - Statistical Anomaly Detection (ContextualZScoreDetector)       |
|  - Mock ESP32 Telemetry Adapter                                   |
+-------------------------------------------------------------------+
```

---

## 2. Key Design Principles

1. **Single Source of Truth:** Neither the React frontend nor the Streamlit fallback duplicates electrical formulas, energy integration, or protection rules.
2. **Protection Independence:** Deterministic electrical protection (`OVERVOLTAGE`, `UNDERVOLTAGE`, `OVERCURRENT`) operates independently of ML models and cannot be bypassed by manual override.
3. **Fair Baseline-vs-Managed Comparison:** Both baseline and managed simulations use identical exogenous schedules, random seeds, and electrical protection policies; only routine occupancy-based energy saving differs.
4. **Model Compatibility Enforcement:** 1-hour ML forecasting is enabled only when the active hotel size (`20`, `50`, or `100` guest rooms), sampling interval (`900 s`), and feature schema match a trained artifact in `artifacts/`. Otherwise, forecasting is gracefully disabled while simulation and protection continue uninterrupted.

---

## 3. Repository Structure

- `src/smart_hotel_energy/` — Core simulation, electrical, hotel, occupancy, automation, energy, savings, ML forecasting, anomaly detection, and FastAPI (`api/`) modules.
- `frontend/` — React + TypeScript + Vite + Tailwind CSS + Apache ECharts SPA (`frontend/dist` is pre-built for single-server production launch).
- `app.py` — Preserved Streamlit fallback dashboard.
- `artifacts/` — Trained `HistGradientBoostingRegressor` `.joblib` artifacts for 20, 50, and 100 guest-room configurations.
- `tests/` — Pytest suite (`68` automated tests covering electrical math, protection, automation, ML, and FastAPI endpoints).
- `scripts/` — Windows launcher (`launch_enerstay.py`), dataset generation, training, and validation scripts.
- `docs/` — Architecture, user manual, demo guide, ML report, test report, limitations, troubleshooting, and screenshots.
- `start_enerstay.bat` / `stop_enerstay.bat` — One-click Windows production launcher and safe PID-scoped shutdown script.
