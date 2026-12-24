# EnerStay AI — Academic Demonstration Guide (7–10 Minutes)

This guided walkthrough demonstrates all core capabilities of EnerStay AI using live simulation—no manual CSV entry required.

---

## Minute 0:00–1:30 — Launch & Overview
1. Double-click `start_enerstay.bat` to open `http://127.0.0.1:8000`.
2. Point out the **Energy Command Center**: warm-light EnerStay AI interface, simulated-data badge, server-side simulation clock, and awaiting-measurement initial state before the first tick.
3. Click **Start** in the top simulation bar and observe automatic virtual sensor updates (power in `kW`, cumulative energy in `kWh`, cost in `INR`).

## Minute 1:30–3:30 — Interactive Digital Hotel & Occupancy Automation
1. Navigate to **Digital Hotel Simulator**.
2. Inspect the 5-zone default layout (Rooms 101–103, Conference Room, Reception) and click **Guest Room 101** to show the architectural isometric cutaway with interactive AC, Ceiling Fan, and 12 V DC LED hotspots.
3. Click **Check-Out** on an occupied room and advance simulation steps past the vacancy delay to show nonessential appliances powering down automatically while **essential equipment remains protected**.

## Minute 3:30–5:30 — Electrical Fault Protection & Recovery
1. On **Digital Hotel Simulator**, inject an **OVERVOLTAGE** fault on a room's AC unit.
2. Observe the pre-protection fault reading, immediate protective trip (`0.00 A / 0.0 W`), and red fault indicator.
3. Navigate to **Electrical Monitoring** and **Alert Center** to show separated AC/DC gauges (`PF: N/A` for 12 V DC LEDs) and deduplicated electrical fault logs.
4. Trigger **Clear & Recover** and point out the **120 s AC restart interlock** before normal operation resumes.

## Minute 5:30–7:30 — Machine Learning Forecasting & Anomaly Detection
1. Navigate to **Settings & Reports** or **AI Intelligence** and switch to **20 Guest Rooms (22 total zones)** at `900 s` sampling interval.
2. Click **Warm Up ML Buffer** to populate the lagged historical features from the simulation engine.
3. Show the **1-Hour Energy Forecast** (`HistGradientBoostingRegressor`, `MAE 0.9197 kWh`, `R² 0.9057`) and explain that `ContextualZScoreDetector` (`threshold=2.5`) detects appliance-level consumption anomalies separately from deterministic voltage/current faults.

## Minute 7:30–9:00 — Savings Intelligence & Report Export
1. Navigate to **Savings Intelligence** to show fair baseline-vs-managed energy avoided (`kWh`) and cost avoided (`INR`).
2. Demonstrate the monthly projection calculator (`100 rooms × 700 W × 4 h/day × 30 days × ₹9/kWh = 8,400 kWh/month, ₹75,600/month`) while noting it is an illustrative projection.
3. Navigate to **Settings & Reports** to download a CSV report, then close with `stop_enerstay.bat`.
