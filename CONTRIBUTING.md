# Contributing to EnerStay AI

1. **Preserve Single Source of Truth:** All electrical calculations, energy integration, and safety interlocks must live in `src/smart_hotel_energy/` (never duplicate them in `frontend/` or `app.py`).
2. **Never Bypass Safety:** Manual overrides and ML predictions must never suppress or bypass Priority 1 electrical fault protection (`OVERVOLTAGE`, `UNDERVOLTAGE`, `OVERCURRENT`).
3. **Simulated Data Transparency:** Never label simulated measurements, synthetic weather, or illustrative financial projections as physical sensor data or measured utility savings.
4. **Testing Requirements Before Committing:**
   - Python/API suite: `.\.venv\Scripts\python.exe -m pytest -v`
   - Frontend build: `cd frontend && npm run build`
5. **No Secrets or PII:** Never commit `.env` files, API tokens, real guest data, `.venv/`, `node_modules/`, or `dist/*.zip`.
