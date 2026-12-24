# GitHub Repository Preparation Guide (`EnerStay-AI`)

## 1. Repository Checklist Before Publishing

- Confirm `.gitignore` excludes `.venv/`, `frontend/node_modules/`, `__pycache__/`, `.pytest_cache/`, `data/*.csv`, `.enerstay.pid`, `dist/*.zip`, and `.env*`.
- Confirm no secrets, API keys, guest PII, or machine-specific paths exist (`requirements-lock.txt` uses `-e .`).
- **Model Artifacts (`artifacts/*.joblib`):** Distributing the pre-trained 20/50/100-room `HistGradientBoostingRegressor` `.joblib` artifacts is optional (~2 MB total). They can also be reproduced offline using the scripts in `scripts/`.
- **Licensing:** No project license (`LICENSE`) has been added automatically. Choose and add a license (e.g., MIT or Apache-2.0) on GitHub only after your academic/team review.

## 2. Exact Commands to Create Backup & Publish Private GitHub Repo

1. **Save a permanent external backup** (outside the repo folder):
   ```powershell
   Copy-Item "dist\smart_hotel_energy_phase8_submission.zip" "$env:USERPROFILE\Documents\EnerStay-AI_Phase8_Backup.zip"
   ```
2. **Initialize Git and create the initial commit:**
   ```powershell
   cd "<path-to-smart_hotel_energy>"
   git init
   git branch -M main
   git add .
   git status
   git commit -m "Initial commit: EnerStay AI Phase 8 prototype"
   ```
3. **Create a private GitHub repository named `EnerStay-AI`** on github.com (do not add a README/license on GitHub if pushing existing history), then push:
   ```powershell
   git remote add origin https://github.com/<your-username>/EnerStay-AI.git
   git push -u origin main
   ```
