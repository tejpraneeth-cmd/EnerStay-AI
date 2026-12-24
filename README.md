# EnerStay AI — Hotel Energy Intelligence

**Academic Project Title:** *AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System*

**Live Public Simulation Demo:** [https://enerstay-ai-demo.onrender.com/](https://enerstay-ai-demo.onrender.com/)  
**Accepted Academic Release:** `v1.0.0` (`main` @ `92d3586b62e3164729a879c9bd7f3b6eef966826`)

> **Academic Simulation Disclaimer:** EnerStay AI is an academic software simulation prototype. All electrical readings, occupancy transitions, weather/cooling assumptions, ESP32 telemetry, and financial savings are **software-simulated** using a simplified electrical model. This project is **not** deployed in a physical hotel, has **no** physical sensor or mains-switching hardware attached, is **not** commercially certified for electrical safety, and is **not** production-ready for unsupervised commercial use.

---

## 1. Problem Statement & Objectives

Hotels incur substantial avoidable electricity costs when HVAC, fans, and lighting remain powered in physically vacant rooms. Conventional keycard-only switches can be bypassed by leaving a spare card inserted or cause disruptive shutoffs when another occupant remains in the room. At the same time, electrical anomalies (overvoltage, undervoltage, overcurrent) require deterministic safety trips that must never depend on or be overridden by machine learning models or manual convenience overrides.

**EnerStay AI** demonstrates an end-to-end software architecture that combines:
1. Separate **230 V AC** ($P = V_{\text{rms}} \cdot I_{\text{rms}} \cdot \text{PF}$) and **12 V DC** ($P = V \cdot I$, PF = `N/A`) electrical simulation.
2. Multi-signal **hotel operational intelligence** fusing stay status, virtual RFID card holder, door contact, presence sensor quality, and housekeeping/maintenance modes.
3. **Deterministic 6-tier safety & automation** with essential-equipment protection and post-fault AC restart interlocks.
4. **Machine learning 1-hour energy forecasting** (`HistGradientBoostingRegressor`) and **advisory statistical anomaly detection** (`ContextualZScoreDetector`).
5. Fair **baseline-vs-managed energy savings** analysis and interactive **9-page React + ECharts** visualization.

---

## 2. Live Demo Guide for Interviewers

**URL:** [https://enerstay-ai-demo.onrender.com/](https://enerstay-ai-demo.onrender.com/)

1. **Open the URL** (no GitHub login or local install required). *If the Render Free instance has spun down after 15 minutes of inactivity, allow ~1 minute for cold-start wake-up.*
2. **Start Simulation:** Click **Start** in the top bar on **Energy Command Center** to observe live simulated power (`kW`), cumulative energy (`kWh`), and cost (`INR`).
3. **Explore Digital Hotel Simulator:** Select **Guest Room 101** to inspect the architectural isometric room cutaway and interactive appliance hotspots.
4. **Test Occupancy & RFID Fusion:** Set **Reservation / Stay** to `Checked Out` while **Presence Sensor** is `Detected` → observe the `Physical: UNCERTAIN` hold state preventing disruptive shutoff. Switch to `Housekeeping` or `Clear` + `Closed` to observe vacancy-based energy saving.
5. **Trigger Electrical Protection:** Inject an `OVERVOLTAGE` fault on Room 101 AC → observe immediate protective shutoff (`0.00 A / 0.0 W`), then click **Clear & Recover** to observe post-fault recovery and AC restart interlocks.
6. **Review Energy Analytics & Savings Intelligence:** Run a **60-Minute Fair Comparison** (identical fault policies, differing only in routine energy-saving automation) and test the monthly projection calculator.
7. **Inspect AI Intelligence:** Switch to **20 Guest Rooms (22)** @ `900 s` in **Settings & Reports**, then click **Preload 20 Warm-up Steps** on **AI Intelligence** to view the 1-hour `HistGradientBoosting` forecast.
8. **Export CSV:** Download simulated telemetry or energy reports from **Settings & Reports** or **Energy Analytics**.

### Public Demo Resource Restrictions
- **Hosting Tier:** Render Free Web Service (`$0/month`, `512 MB` RAM, `0.1 vCPU`, ephemeral disk).
- **Hotel Size Cap:** Limited to **20 guest rooms (`22` total zones)** in public demo mode.
- **Visitor Isolation:** Each visitor receives an isolated simulation session via an `HttpOnly`, `SameSite=Lax`, `Secure` cookie (`900 s` idle TTL, `1,000`-record history cap, per-session rate limiting). Simulation state resets on session expiry or server restart.
- **Concurrency Note:** Configured with a conservative limit of `6` concurrent LRU sessions (`ENERSTAY_MAX_SESSIONS=6`); two independent visitor sessions were verified live, while 6-session concurrent load remains an unverified configured ceiling.

---

## 3. System Architecture & Technology Stack

```
+-----------------------------------------------------------------------+
|  React 19 + TypeScript + Vite 6 + Tailwind CSS + Apache ECharts       |
|  9 Lazy-Loaded Pages · Isometric Room Cutaways · Same-Origin /api     |
+-----------------------------------+-----------------------------------+
                                    | HTTP/JSON + HttpOnly Session Cookie
+-----------------------------------v-----------------------------------+
|  FastAPI Backend (src/smart_hotel_energy/api/main.py)                 |
|  - Serves built frontend/dist at /                                    |
|  - SessionManager (per-visitor isolation in public demo mode)         |
|  - Shared immutable ModelBundle cache (_BUNDLE_CACHE)                 |
+-----------------------------------+-----------------------------------+
                                    |
+-----------------------------------v-----------------------------------+
|  Core Python Simulation & Intelligence Engine (src/smart_hotel_energy)|
|  - Electrical Model (230V AC RMS*PF & 12V DC)                         |
|  - Multi-Signal Occupancy & Operational Fusion                        |
|  - 6-Tier Deterministic Protection & Automation Controller            |
|  - Elapsed-Time Energy & INR Tariff Accumulator                       |
|  - HistGradientBoosting Forecasting + ContextualZScoreDetector        |
+-----------------------------------------------------------------------+
```

- **Backend:** Python 3.12, FastAPI, Pydantic, Pandas, NumPy, Scikit-learn, Joblib, Uvicorn
- **Frontend:** React 19, TypeScript, Vite 6, Tailwind CSS 4, Apache ECharts (`echarts/core`), Lucide Icons
- **Fallback Local UI:** Streamlit + Plotly (`app.py`)
- **Cloud Container:** Multi-stage `Dockerfile` (`node:22-alpine` → `python:3.12-slim`) + `render.yaml`

---

## 4. The Nine Dashboard Modules

1. **Energy Command Center** — Hotel-wide demand (`kW`), energy (`kWh`), cost (`INR`), savings gauge, 1-hour ML forecast, isometric room preview, and action feed.
2. **Digital Hotel Simulator** — Multi-zone grid, floor pagination, Check-In/Check-Out, virtual RFID/presence/door/mode controls, fault injection, and architectural cutaways (Guest Room, Conference Room, Reception).
3. **Electrical Monitoring** — AC/DC voltage gauges, threshold bands (`207–253 V` AC), power factor (`N/A` for DC), and fault timeline.
4. **Device Management** — Searchable appliance inventory, rated vs. live measurements, manual toggles, and override controls.
5. **Energy Analytics** — Time-series demand, room/appliance/supply/occupancy splits, and CSV export.
6. **Savings Intelligence** — Fair baseline-vs-managed simulation comparison and configurable monthly projection calculator (`100 rooms × 700 W × 4 h/day × 30 days × ₹9/kWh = 8,400 kWh/mo, ₹75,600/mo`).
7. **Alert Center** — Separated electrical safety faults, statistical anomalies, energy wastage alerts, and automation timeline.
8. **AI Intelligence** — Model compatibility check, warm-up buffer, 1-hour forecast metrics, and advisory recommendations.
9. **Settings & Reports** — Hotel configuration, tariff, simulation reset, and 5 simulated CSV report downloads.

---

## 5. Verified Screenshots

| Local Mobile (`390×844`) — Command Center | Local Mobile (`390×844`) — Simulator (22 Zones) | Local Mobile (`390×844`) — Simulator (5 Zones) |
|---|---|---|
| ![Local Mobile Command Center](docs/screenshots/checkpoint_e_production_verified.png) | ![Local Mobile Simulator 22 Zones](docs/screenshots/checkpoint_d_9pages_verified.png) | ![Local Mobile Simulator 5 Zones](docs/screenshots/phase8_browser_verified.png) |

---

## 6. Electrical, ML & Testing Summary

- **Deterministic Protection Priority:** Electrical faults (`OVERVOLTAGE`, `UNDERVOLTAGE`, `OVERCURRENT`) execute at Priority 1 with `120 s` recovery delay and `180 s` AC minimum restart interval. Manual override never bypasses electrical safety, and essential equipment is protected from routine vacancy shutoffs.
- **Synthetic Dataset & Forecasting (`HistGradientBoostingRegressor`):** Trained on reproducible synthetic hotel time-series (`70%` train / `15%` validation / `15%` test chronological splits with a `4`-step purge gap) to predict next **1-hour (`4 × 15-min`)** hotel energy (`kWh`):
  - **20 Guest Rooms (`22` zones, `90` days / `8,640` rows, cloud-built artifact):** `MAE = 0.9157 kWh`, `RMSE = 1.1722 kWh`, $R^2 = 0.9062$ (**+46.11%** MAE improvement vs. persistence baseline). *(Note: $R^2$ is the coefficient of determination, not classification accuracy.)*
  - **50 & 100 Guest Rooms (local validation):** `50` rooms (`MAE 1.5665 kWh`, $R^2 = 0.9503$); `100` rooms (`MAE 2.4172 kWh`, $R^2 = 0.9683$).
- **Advisory Anomaly Detection (`ContextualZScoreDetector`, `z_threshold=2.5`):** Clean held-out test `Precision = 1.0000`, `Recall = 0.9467–0.9552`, `F1 = 0.9726–0.9771`. **Known Limitation:** Under `3–5%` synthetic sensor noise, precision drops to `0.0360–0.0744` due to elevated false positives (`8.85%–24.53%` FPR), so anomaly detection is strictly **advisory** and cannot trigger appliance shutdown.
- **Automated Tests:** **`78 passed, 1 warning`** on `portfolio-deployment` (`pytest -v`, including `test_public_demo_isolation.py`); **`74 passed, 1 warning`** on `v1.0.0`. Frontend `tsc -b && vite build` exited with code `0`.

---

## 7. Local Setup & Startup (Windows PowerShell 5.1)

**Prerequisites:**
- **Python 3.12** (`>=3.12,<3.13`)
- **`uv`** package manager (or standard `venv` + `pip`)
- **Node.js 20+** and **`npm`** (required to rebuild `frontend/dist` from a clean Git checkout)

```powershell
# 1. Create and activate Python 3.12 virtual environment
uv venv --python 3.12 .venv
.\.venv\Scripts\Activate.ps1

# 2. Install locked dependencies
uv pip install -r requirements-lock.txt

# 3. Build frontend & reproduce ML bundle (if starting from clean Git checkout)
Set-Location frontend
npm ci
npm run build
Set-Location ..
.\.venv\Scripts\python.exe -m smart_hotel_energy.ml.trainer --days 90 --rooms 20 --interval 900 --seed 42 --out artifacts/hotel_ml_bundle.joblib

# 4. Launch single-server app (http://127.0.0.1:8000)
.\start_enerstay.bat

# Stop cleanly:
.\stop_enerstay.bat
```

---

## 8. Known Issues, Limitations & Future Hardware Roadmap

- **Known Issues:**
  1. `/favicon.ico` returns `HTTP 404` (cosmetic).
  2. Vite build emits a `>500 kB` chunk warning for `echarts-core` (`534.51 kB`, `gzip: 179.84 kB`, cosmetic).
  3. Running `python -m smart_hotel_energy.ml.trainer` emits a `runpy` module-import warning, and container builds may emit a Joblib CPU-count warning.
  4. `requirements.txt` uses lower-bounded (`>=`) ranges; exact reproducibility uses `requirements-lock.txt`.
  5. `telemetry_history` in `runtime_service.py` slices the last `300` global records, which truncates per-appliance voltage trend history at larger hotel sizes (`4` points/appliance at 20 rooms, `0` points for `room_001_ac_1` at 100 rooms).
  6. **Outstanding Cloud Verification Items:** Live Render CPU/RAM dashboard graphs, 6-session concurrent capacity, measured cold-start wake-up duration, live TTL expiry/eviction/rate-limit, cross-origin mutation protection, full live fault/automation scenario matrix, and downloads of the remaining 4 CSV report types (`/energy`, `/faults`, `/events`, `/savings`) remain unverified on the hosted instance.
- **Future Hardware Integration:** Documented conceptually in [docs/HARDWARE_INTEGRATION.md](docs/HARDWARE_INTEGRATION.md) (ESP32, RC522 RFID, mmWave presence, magnetic door contact, low-voltage INA219 DC bench demo only; never connect ESP32/INA219 directly to 230 V mains).

---

## 9. Third-Party Acknowledgements

Built using open-source ecosystems including FastAPI (MIT), Pydantic (MIT), React (MIT), Vite (MIT), Tailwind CSS (MIT), Apache ECharts (Apache-2.0), Lucide Icons (ISC), Scikit-learn (BSD-3-Clause), Pandas (BSD-3-Clause), NumPy (BSD-3-Clause), Joblib (BSD-3-Clause), Uvicorn (BSD-3-Clause), Streamlit (Apache-2.0), and Plotly (MIT). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for applicable license texts and copyright notices.
