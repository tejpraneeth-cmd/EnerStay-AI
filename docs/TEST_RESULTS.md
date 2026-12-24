# Verified Test & Validation Results

> **Note:** All results below were observed directly from running the automated test suite and `validation_suite.py` in Python 3.12.13.

## 1. Forecasting Results (Held-Out Test Sets)

| Hotel Scale | Selected Model (Val MAE) | Test MAE (kWh) | Test RMSE (kWh) | Test $R^2$ | vs. Persistence |
| :--- | :--- | :---: | :---: | :---: | :---: |
| 20 guest rooms (22 total, 90d) | `HistGradientBoosting(lr=0.10)` | 0.9197 | 1.1754 | 0.9057 | +45.88% |
| 50 guest rooms (52 total, 30d) | `HistGradientBoosting(lr=0.05)` | 1.5665 | 1.9752 | 0.9503 | +55.75% |
| 100 guest rooms (102 total, 30d) | `HistGradientBoosting(lr=0.05)` | 2.4172 | 2.9989 | 0.9683 | +59.57% |

## 2. Appliance-Level Statistical Anomaly Detection & Stress Tests

- **Clean Held-Out Test (`seed=303`)**: `ContextualZScoreDetector(thr=2.5)` → Precision `1.0000`, Recall `0.9552`, F1 `0.9771` (`TP=64, FP=0, TN=8573, FN=3`, mean delay `0.16` steps).
- **Stress Tests (Frozen detector, no re-tuning)**:
  - `Stress-A (Noisy + Mild Drift, 5% noise)`: Recall `0.9655`, Precision `0.0385`, F1 `0.0740` (`TP=84, FP=2098, TN=6455, FN=3`, `26` detected / `0` missed events, `24.282` false alerts/100 rows, mean delay `0.12` steps).
  - `Stress-B (Frequent Transitions, 3% noise)`: Recall `0.9683`, Precision `0.0744`, F1 `0.1382` (`TP=61, FP=759, TN=7818, FN=2`, `22` detected / `0` missed events, `8.785` false alerts/100 rows, mean delay `0.09` steps).
  - `Stress-C (Extended Persistent, 4% noise)`: Recall `0.9828`, Precision `0.0360`, F1 `0.0694` (`TP=57, FP=1528, TN=7054, FN=1`, `22` detected / `0` missed events, `17.685` false alerts/100 rows, mean delay `0.00` steps).
  - *Interpretation*: Because `sigma` was estimated on low-noise normal data (`~0.02`), injecting 3–5% sensor noise exceeds `2.5 * sigma`, preserving near-100% recall while increasing false positives—demonstrating the need for noise-aware `sigma` calibration or multi-step persistence filtering in noisy environments.

## 3. 24-Hour Fair Baseline vs. Managed Savings (900s interval, ₹9/kWh)

| Guest Rooms | Total Rooms | Baseline (kWh) | Managed (kWh) | Avoided (kWh) | Reduction (%) | Est. Cost Avoided (INR) | Auto Actions |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 20 | 22 | 714.3620 | 395.0162 | 319.3458 | 44.70% | ₹2,874.11 | 522 |
| 50 | 52 | 1688.4920 | 948.0530 | 740.4390 | 43.85% | ₹6,663.95 | 1,288 |
| 100 | 102 | 3312.0420 | 1952.3878 | 1359.6542 | 41.05% | ₹12,236.89 | 2,482 |
