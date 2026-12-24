# Changelog

All notable phases of **EnerStay AI — Hotel Energy Intelligence** are documented below.

## [Phase 8] — Hotel Operational Intelligence, Validation & GitHub Readiness
- Extended `VirtualOccupancySensor` with multi-signal operational state (`StayStatus`, `PhysicalOccupancyStatus`, `RfidCardStatus`, `DoorStatus`, `PresenceSensorStatus`, `OperationalMode`, and `UNCERTAIN` hold logic).
- Updated `AutomationController` to hold routine shutoff during occupancy uncertainty (`OCCUPANCY_UNCERTAIN_HOLD`) and support housekeeping/maintenance policies while preserving Priority 1 electrical safety.
- Added `POST /api/rooms/{room_id}/operational` and integrated virtual stay/RFID/presence/door/mode controls into `HotelSimulatorPage.tsx`.
- Added `tests/test_phase8_operational_scenarios.py` (total **74 passing tests**).
- Added `docs/HARDWARE_INTEGRATION.md`, `docs/SCENARIO_VALIDATION.md`, `docs/COMMERCIAL_READINESS.md`, `docs/GITHUB_SETUP.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `SECURITY.md`, and updated `README.md`.

## [Phase 7] — EnerStay AI Professional UI/UX & FastAPI Architecture
- Built 9-page React + TypeScript + Tailwind CSS + Apache ECharts frontend with isometric architectural room SVGs (`Guest Room`, `Conference Room`, `Reception`) and FastAPI single-server production serving.
- Added one-click Windows launchers (`start_enerstay.bat`, `stop_enerstay.bat`, `scripts/launch_enerstay.py`).
- Reduced Vite entry bundle from `1,368.57 kB` to `260.31 kB` via selective `echarts/core` imports and lazy route splitting.

## [Phases 1–6] — Core Simulation, Protection, Automation & ML Engine
- Implemented AC (`P = V * I * PF`) & DC (`P = V * I`) electrical modeling, 102-zone hotel scaling, elapsed-time kWh integration, `120 s`/`180 s` protection interlocks, `HistGradientBoostingRegressor` 1-hour forecasting (20/50/100 rooms), `ContextualZScoreDetector` anomaly detection, and Streamlit fallback (`app.py`).
