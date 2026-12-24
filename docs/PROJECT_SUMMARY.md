# EnerStay AI — Final Project Summary

## 1. Project Identity
- **Product Name:** EnerStay AI — Hotel Energy Intelligence
- **Academic Title:** AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System
- **Stack:** Python 3.12, FastAPI, Pydantic, Pandas, NumPy, Scikit-learn, Joblib, React 19, TypeScript, Vite, Tailwind CSS, Apache ECharts, and Streamlit (fallback).

## 2. Key Capabilities Delivered (Phases 1–7)
- **Virtual Electrical & Multi-Room Hotel Engine:** Configurable 5-zone up to 102-zone hotels (`100` guest rooms + Conference Room + Reception) with separate 230 V AC (`P = V * I * PF`) and 12 V DC (`P = V * I`, PF = N/A) appliances.
- **Deterministic Protection & Automation:** Overvoltage, undervoltage, and overcurrent trip protection, `120 s` post-fault AC restart interlock, alert deduplication, essential-equipment protection, and occupancy-driven energy saving.
- **Machine Learning & Statistical Intelligence:**
  - `HistGradientBoostingRegressor` 1-hour energy forecasting for `20` (`MAE 0.9197 kWh`, `R² 0.9057`), `50` (`MAE 1.5665 kWh`, `R² 0.9503`), and `100` (`MAE 2.4172 kWh`, `R² 0.9683`) guest-room hotels.
  - `ContextualZScoreDetector` (`threshold=2.5`) appliance-level consumption anomaly detection (`F1 = 0.9771` on clean held-out data).
- **Professional 9-Page Dashboard:** Warm-light EnerStay AI web application with interactive isometric architectural room SVGs (Guest Room, Conference Room, Reception), single-server FastAPI production serving, and one-click Windows launchers (`start_enerstay.bat` / `stop_enerstay.bat`).

## 3. Verification & Third-Party Attribution
- **Automated Tests:** `68 passed, 1 warning in 19.43s` (`pytest`).
- **Frontend Production Build:** `tsc -b && vite build` succeeded in `6.45s` (`260.31 kB` entry chunk).
- **Design & Open-Source Inspiration:** Visual architecture inspired by Energy Data Visualization UI concepts and established open-source ecosystems (OpenEnergyMonitor `emoncms`, ThingsBoard, Grafana, Apache ECharts, and shadcn/ui); all EnerStay AI code, simulation logic, and SVG assets are original.
