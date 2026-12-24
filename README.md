# EnerStay AI — Hotel Energy Intelligence

**Academic Project Title:** *AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System*

> **Simulation Notice:** EnerStay AI is a software-based interactive hotel electrical simulation, operational occupancy fusion, deterministic protection/automation engine, and machine learning forecasting prototype. All electrical, occupancy, temperature, and savings metrics are **simulated** using a simplified electrical model—not physical sensor readings or certified utility measurements.

---

## Problem Statement

Hotels experience substantial electricity waste when HVAC, fans, and lighting remain active in physically vacant rooms, while naive keycard-only switches can be defeated by spare cards or cause disruptive shutoffs when another occupant remains. Meanwhile, voltage swells/sags and overcurrent events require deterministic safety trips independent of AI models. EnerStay AI addresses these challenges in a unified, inspectable software simulation platform.

---

## Dashboard Screenshots

| Production Dashboard (1440×900) | 9-Page Verification |
|---|---|
| ![EnerStay AI Production Dashboard](docs/screenshots/checkpoint_e_production_verified.png) | ![EnerStay AI 9-Page Verification](docs/screenshots/checkpoint_d_9pages_verified.png) |

---

## Key Features

- **AC & DC Electrical Simulation:** Single-phase 230 V AC ($P = V_{\text{rms}} \cdot I_{\text{rms}} \cdot \text{PF}$) and 12 V DC LED lighting ($P = V \cdot I$, PF = `N/A`).
- **Multi-Signal Hotel Operational Model:** Separates `StayStatus` (Checked In/Out), `PhysicalOccupancyStatus` (`OCCUPIED` / `VACANT` / `UNCERTAIN`), `RfidCardStatus`, `DoorStatus`, `PresenceSensorStatus` (`DETECTED` / `CLEAR` / `STALE` / `UNAVAILABLE`), and `OperationalMode` (`NORMAL` / `HOUSEKEEPING` / `MAINTENANCE`) without storing guest PII.
- **Deterministic Electrical Protection:** Overvoltage, undervoltage, and overcurrent trip protection, `120 s` fault recovery delay, `180 s` AC minimum restart interval, essential-equipment protection, and alert deduplication. Manual override never bypasses electrical faults.
- **Machine Learning & Statistical Anomaly Detection:**
  - **1-Hour Energy Forecasting (`HistGradientBoostingRegressor`):** Trained separately on reproducible synthetic datasets for `20` (`MAE 0.9197 kWh`, `R² 0.9057`), `50` (`MAE 1.5665 kWh`, `R² 0.9503`), and `100` (`MAE 2.4172 kWh`, `R² 0.9683`) guest-room hotels @ `900 s` interval.
  - **Appliance Anomaly Detection (`ContextualZScoreDetector`, `threshold=2.5`):** Clean held-out `F1 = 0.9771` (`Precision 1.0000`, `Recall 0.9552`). Under `3–5%` sensor noise, recall remains `0.9655–0.9828` while precision drops to `0.0360–0.0744`.
- **9-Page React + ECharts Frontend & Streamlit Fallback:** Interactive isometric architectural room cutaways (Guest Room, Conference Room, Reception), single-server FastAPI production serving, and preserved `app.py` fallback.

---

## System Architecture & Technology Stack

- **Backend:** Python 3.12, FastAPI, Pydantic, Pandas, NumPy, Scikit-learn, Joblib
- **Frontend:** React 19, TypeScript, Vite 6, Tailwind CSS, Apache ECharts (tree-shaken `echarts/core`), Lucide Icons
- **Fallback UI:** Streamlit + Plotly (`app.py`)
- **Details:** See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

---

## Reproducible Windows Setup (From a Clean Extracted Folder)

**Prerequisites:** Python 3.12+, `uv` (or `pip`), and Node.js 20+ / `npm` (only needed if rebuilding `frontend/dist`).

```powershell
# 1. Create and activate a virtual environment
uv venv --python 3.12 .venv
.\.venv\Scripts\Activate.ps1

# 2. Install locked dependencies and editable package
uv pip install -r requirements-lock.txt

# 3. (Optional) Rebuild frontend production bundle
cd frontend
npm install
npm run build
cd ..
```

---

## Startup & One-Click Launcher

- **One-Click Production Mode (Recommended):** Double-click **`start_enerstay.bat`** (or run `.\start_enerstay.bat`) to launch FastAPI serving `frontend/dist` at `http://127.0.0.1:8000`. Run **`stop_enerstay.bat`** to stop cleanly.
- **Two-Terminal Dev Mode:** Run `.\.venv\Scripts\python.exe -m uvicorn smart_hotel_energy.api.main:app --host 127.0.0.1 --port 8000` in Terminal 1 and `cd frontend && npm run dev` in Terminal 2.
- **Streamlit Fallback:** `.\.venv\Scripts\python.exe -m streamlit run app.py`.

---

## Testing & Verification

```powershell
# Python & FastAPI automated test suite (74 tests)
.\.venv\Scripts\python.exe -m pytest -v

# Frontend TypeScript & production build
cd frontend
npm run build
```

See [docs/TEST_REPORT.md](docs/TEST_REPORT.md) and [docs/SCENARIO_VALIDATION.md](docs/SCENARIO_VALIDATION.md).

---

## Documentation & Roadmaps

- [User Manual](docs/USER_MANUAL.md) | [Demo Guide](docs/DEMO_GUIDE.md)
- [ML Model Report](docs/ML_MODEL_REPORT.md) | [Project Limitations](docs/PROJECT_LIMITATIONS.md)
- [Future Hardware Integration](docs/HARDWARE_INTEGRATION.md) | [Commercial Readiness](docs/COMMERCIAL_READINESS.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md) | [GitHub Setup](docs/GITHUB_SETUP.md)

---

## Third-Party Acknowledgements

Design and architectural concepts were informed by established open-source energy and IoT ecosystems including OpenEnergyMonitor (`emoncms`), ThingsBoard, Grafana, Apache ECharts, and `shadcn/ui`. All EnerStay AI simulation logic, APIs, and isometric SVG assets are original to this project.
