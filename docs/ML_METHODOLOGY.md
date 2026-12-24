# Machine Learning & Statistical Anomaly Detection Methodology

## 1. Distinction Between Forecasting ML and Statistical Anomaly Detection

- **Energy Forecasting (Trained Machine Learning)**: Uses **`HistGradientBoostingRegressor`** (selected by lowest validation MAE among 7 candidate models) to predict total hotel energy consumption in **kWh over the next 1 hour** (`t+1` to `t+4` at 15-minute intervals).
- **Appliance-Level Anomaly Detection (Statistical Method)**: Uses **`ContextualZScoreDetector`**, a per-category statistical residual detector ($|r - \mu| / \sigma > \text{threshold}$), which outperformed Isolation Forest (`0.9771` vs `0.2804` F1 on validation) on normalized appliance power residuals.

## 2. Forecasting Feature Engineering & Leakage Prevention

- **Target**: `target_next_1h_energy_kwh` = $\sum_{k=1}^{4} E_{t+k}$.
- **Features (`FORECAST_FEATURE_COLUMNS`, 17 columns)**: Calendar (`hour`, `day_of_week`, `is_weekend`) and strictly lagged (`shift >= 1`) occupancy, active appliance/AC counts, lagged power, lagged interval energy, 1h/4h rolling averages, and lagged synthetic outdoor temperature.
- **Chronological Split**: 70% Train / 15% Validation / 15% Test with **4-step purge gaps** between splits to prevent overlapping target windows from leaking across boundaries.
- **Compatibility Enforcement**: `JoblibEnergyPredictor.check_compatibility()` blocks forecasts if the active hotel room count, sampling interval, horizon, or feature schema does not match the loaded `ModelBundle`.

## 3. Public Dataset Offline Benchmark Instructions

Due to offline sandbox restrictions, external datasets are not downloaded automatically. To run the separate UCI Appliances Energy Prediction benchmark offline:
1. Download `energydata_complete.csv` from the UCI Machine Learning Repository (Candanedo et al., 2017).
2. Place it at `data/external/energydata_complete.csv`.
3. Run:
   ```powershell
   .\.venv\Scripts\python.exe -m smart_hotel_energy.ml.public_dataset_eval --csv data/external/energydata_complete.csv
   ```
   *(Note: Residential appliance data does not validate hotel-specific occupancy or appliance voltage faults.)*
