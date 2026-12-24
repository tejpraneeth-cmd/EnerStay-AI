# EnerStay AI — Troubleshooting Guide

## 1. Port `8000` Is Already in Use
- Run `stop_enerstay.bat` first if a previous EnerStay AI instance is still running.
- If another application occupies port `8000`, `start_enerstay.bat` will report the port conflict instead of starting a duplicate server. Stop the conflicting process or pass a different port to `uvicorn` manually:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn smart_hotel_energy.api.main:app --host 127.0.0.1 --port 8001
  ```

## 2. Missing `.venv` or `frontend/dist`
- Verify `.venv\Scripts\python.exe` exists in the project root.
- If `frontend/dist` is missing, rebuild the production frontend:
  ```powershell
  cd frontend
  npm run build
  ```

## 3. ML Forecast Shows "Warm-up Required" or "Incompatible Configuration"
- **Incompatible Configuration:** Switch to **20**, **50**, or **100** Guest Rooms and set the sampling interval to **900 s (15 min)** on **Settings & Reports** or **AI Intelligence**.
- **Warm-up Required:** Click **Warm Up ML Buffer** on **AI Intelligence** (or run at least 4 simulation steps) so lagged features are populated.

## 4. Browser Shows Stale UI After Frontend Edits
- Hard-refresh the browser (`Ctrl+Shift+R`) or rebuild `frontend/dist` via `npm run build` before restarting `start_enerstay.bat`.
