# EnerStay AI — User Manual

## 1. Launching the Application

### Recommended: One-Click Production Mode
- Run `start_enerstay.bat` from the project folder.
- FastAPI serves both the REST API (`/api/*`) and the built React frontend (`/`) at `http://127.0.0.1:8000`.
- Run `stop_enerstay.bat` when finished to cleanly terminate the PID recorded in `.enerstay.pid`.

### Streamlit Fallback
- Run `.\.venv\Scripts\python.exe -m streamlit run app.py` if you want to inspect the original Streamlit interface.

---

## 2. Simulation Runtime Controls

Located in the top header bar across all pages:
- **Start / Pause / Resume / Step / Reset:** Controls the server-side simulation clock independently of wall-clock time.
- **Pause Behavior:** Freezes simulation time and stops energy accumulation (`kWh`).
- **Polling Safety:** Navigating between pages or refreshing the browser never advances simulation ticks or duplicates energy integration.
- **Before First Step:** Appliances display rated specifications and an awaiting-measurement state (`0.00 A`, `0.0 W`) rather than fabricated instantaneous readings.

---

## 3. Using Each Page

1. **Energy Command Center:** Monitor hotel-wide instantaneous power (`kW`), cumulative energy (`kWh`), estimated cost (`INR`), occupancy summary, active faults, and the selected room's interactive isometric cutaway.
2. **Digital Hotel Simulator:** Switch between the default 5-zone hotel (Rooms 101–103, Conference Room, Reception) or 20, 50, and 100 guest-room configurations. Click any room card to inspect appliances, toggle occupancy (Check-In / Check-Out), or inject electrical faults (`OVERVOLTAGE`, `UNDERVOLTAGE`, `OVERCURRENT`) and consumption anomalies.
3. **Electrical Monitoring:** Inspect AC (`230 V` nominal) and DC (`12 V` nominal) gauges, threshold bands, and fault history. DC appliances display `PF: N/A`.
4. **Device Management:** Filter appliances by room, type, or supply (`AC`/`DC`). Toggle manual ON/OFF or routine automation override. *Note: Manual override never bypasses electrical fault protection.*
5. **Energy Analytics:** Review instantaneous vs. peak demand, room-level and appliance-level energy splits, occupied vs. vacant consumption, and export CSV telemetry.
6. **Savings Intelligence:** Compare baseline vs. managed simulation energy (using identical fault-protection policies) and use the configurable monthly calculator (e.g., `100 rooms × 700 W × 4 h/day × 30 days × ₹9/kWh = 8,400 kWh/month, ₹75,600/month`).
7. **Alert Center:** Filter electrical safety faults, statistical consumption anomalies, and energy-wastage alerts separately. Acknowledging an alert does not clear an active fault.
8. **AI Intelligence:** View active hotel-size compatibility (`20`, `50`, or `100` guest rooms @ `900 s` interval), run the ML warm-up buffer if needed, and inspect 1-hour forecast & contextual Z-score anomaly results.
9. **Settings & Reports:** Configure hotel size, sampling interval, electricity tariff (`INR/kWh`), and download full CSV reports.
