# EnerStay AI — Automated & Browser Test Report

## 1. Python & FastAPI Automated Test Suite

- **Command:** `.\.venv\Scripts\python.exe -m pytest -v`
- **Result:** **`74 passed, 1 warning in 17.92s`** (`0 failed`, `0 skipped`; 1 upstream `StarletteDeprecationWarning` from `fastapi/testclient.py` regarding `httpx`).
- **Coverage Areas:**
  - **Phases 1–2:** AC (`P = V * I * PF`) & DC (`P = V * I`) electrical math, exact voltage/current boundaries, `NaN`/`Inf`/`bool` rejection, unique IDs, 100-room scaling, occupancy & vacancy delay, elapsed-time energy integration, duplicate/out-of-order timestamp protection, alert deduplication, baseline-vs-managed fairness, monthly savings math (`280 kWh/day`, `8,400 kWh/month`, `₹75,600/month`), and reproducible CSV export.
  - **Phases 3–6:** Live simulation runtime, pause/resume/reset, pre-protection & post-protection readings, `120 s` recovery & `180 s` AC restart interlock, ML target alignment, 4-step purge gap, model compatibility enforcement, and `ContextualZScoreDetector`.
  - **Phase 7:** FastAPI endpoints, `GET /` serving EnerStay AI production HTML, repeated `GET /api/state` polling non-duplication, invalid config `422` validation, `POST /api/simulation/warmup`, and `POST /api/savings/project`.
  - **Phase 8 (`tests/test_phase8_operational_scenarios.py`):** Check-in without entering, arrival & return before delay, card removal while occupant remains, spare card in empty room, check-out while presence detected (`UNCERTAIN` hold), housekeeping & maintenance modes, stale/unavailable sensors, simultaneous electrical faults, essential & manual override protection, zero baseline & negative savings, 100-room reset, and `POST /api/rooms/{room_id}/operational`.

---

## 2. Frontend TypeScript & Vite Production Build

- **Command:** `npm run build` (`tsc -b && vite build` in `frontend/`)
- **Exit Code:** `0` (`built in 5.57s`).
- **Bundle Sizes:** `index` entry chunk `260.42 kB` (`gzip: 78.78 kB`), `HotelSimulatorPage` lazy chunk `17.62 kB` (`gzip: 4.69 kB`), `echarts-core` `534.51 kB` (`gzip: 179.84 kB`).
