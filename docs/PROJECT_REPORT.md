# Project Report: AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection and Intelligent Power Management System

## 1. Abstract
This project presents an academic software prototype for smart hotel energy monitoring, deterministic voltage/current fault protection, rule-based occupancy power management, statistical appliance-level anomaly detection, and machine-learning energy forecasting. Built in Python 3.12 with Streamlit, Plotly, Pandas, NumPy, and Scikit-learn, the system simulates multi-room AC and DC hotel loads, achieves up to $R^2 = 0.9683$ on 1-hour-ahead energy forecasting (`HistGradientBoostingRegressor`), achieves `0.9771` F1-score on clean held-out appliance consumption anomalies (`ContextualZScoreDetector`), and demonstrates `41.05%–44.70%` simulated energy avoidance in 24-hour fair baseline-versus-managed comparisons.

## 2. Introduction
Hospitality buildings operate 24/7 with diverse electrical loads (HVAC, fans, lighting) across guest rooms and common areas. Software-based simulation enables safe validation of monitoring, protection, and AI forecasting algorithms prior to physical hardware deployment.

## 3. Motivation
Unoccupied guest rooms frequently leave HVAC and fans running, while grid voltage sags, swells, and appliance overcurrents threaten equipment longevity and guest safety.

## 4. Problem Statement
Design a modular, reproducible software simulator that: (a) models AC and DC hotel appliances accurately, (b) enforces deterministic electrical protection independent of AI, (c) reduces vacant-room wastage while protecting essential loads and guest comfort, and (d) forecasts next-hour hotel energy demand without data leakage.

## 5. Research Gap
Existing building-energy ML studies (e.g., Candanedo et al., 2017) focus on residential aggregate prediction using environmental sensors, whereas hotel-scale prototypes often lack strict separation between deterministic electrical protection, rule-based occupancy control, and leakage-free forecasting. Furthermore, aggregate-level anomaly detectors (such as hotel-level Isolation Forest, which achieved only `0.0411` recall in our Phase 4 experiment) miss small appliance-level faults unless normalized at the appliance level.

## 6. Project Objectives
1. Model configurable AC (230 V) and DC (5 V, 12 V, 24 V) hotel appliances.
2. Implement deterministic overvoltage, undervoltage, and overcurrent protection.
3. Build a 6-priority rule-based energy management engine.
4. Train and evaluate leakage-free 1-hour energy forecasting models across 20, 50, and 100 guest rooms.
5. Implement appliance-level contextual consumption anomaly detection.
6. Provide an interactive 9-section Streamlit dashboard and a mocked ESP32 JSON adapter.

## 7. Proposed Methodology
An incremental 6-phase software engineering approach: Phase 1 (core electrical & appliance models), Phase 2 (multi-room hotel, occupancy, kWh/INR accounting, automation, savings, CSV generation), Phase 3 (live runtime & Streamlit dashboard), Phase 4 (ML forecasting & leakage prevention), Phase 5 (appliance-level anomaly detection, size-aware models, mock ESP32), and Phase 6 (stress testing, validation, documentation).

## 8. System Architecture
See [docs/ARCHITECTURE.md](ARCHITECTURE.md) for the Mermaid system architecture and automation priority flowcharts.

## 9. Software and Hardware Requirements
- **Software**: Windows/Linux, Python 3.12.13, `uv`, `streamlit==1.69.0`, `plotly==7.3.0`, `pandas==3.1.2`, `numpy==2.5.5`, `scikit-learn==1.10.0`, `joblib==1.6.0`, `pytest==9.2.0`.
- **Hardware (Future Scope)**: ESP32 microcontroller with isolated voltage/current sensors (not connected in this software prototype).

## 10. Electrical Equations
- $P_{\text{DC}} = V \times I$
- $P_{\text{AC}} = V_{\text{rms}} \times I_{\text{rms}} \times \text{PF}$
- $S_{\text{AC}} = V_{\text{rms}} \times I_{\text{rms}}$
- $E_{\text{kWh}} = \frac{P_{\text{W}}}{1000} \times \frac{\Delta t}{3600}$

## 11. Virtual Sensor Implementation
`VirtualAppliance` and `timeseries.py` generate deterministic and seeded-variation readings tagged `is_simulated=True` and `source="simulated_virtual_sensor"`.

## 12. Hotel Occupancy Simulation
`VirtualOccupancySensor` models occupied/vacant states, configurable vacancy delays, and seeded check-in/check-out schedules.

## 13. Machine Learning Forecasting Methodology
`HistGradientBoostingRegressor` predicts `target_next_1h_energy_kwh` using 17 strictly lagged/calendar features, 70/15/15 chronological splits with 4-step purge gaps, and strict hotel-size/interval compatibility enforcement. See [docs/ML_METHODOLOGY.md](ML_METHODOLOGY.md).

## 14. Statistical Anomaly Detection Methodology
`ContextualZScoreDetector` evaluates normalized per-category power residuals ($|r - \mu| / \sigma > 2.5$), distinguishing consumption anomalies from deterministic electrical faults and vacant-room wastage.

## 15. Automatic Power Management
6-tier priority: (1) Electrical fault protection, (2) Essential equipment protection, (3) Manual override, (4) Occupancy-based shutoff with hysteresis/AC restart delays, (5) Excessive power alerts, (6) Normal operation.

## 16. Experimental Setup
90-day 20-room dataset (`8,640` hotel rows, `missing=0`, `dup=0`), plus 30-day 50-room and 100-room datasets at `900 s` intervals, `seed=42`, tariff `₹9.0/kWh`.

## 17. Actual Test Results
See [docs/TEST_RESULTS.md](TEST_RESULTS.md) for full forecasting, anomaly stress-test, and fault tables.

## 18. Energy Savings Analysis
24-hour fair simulations (identical fault protection in both runs) yielded `44.70%` (20 rooms), `43.85%` (50 rooms), and `41.05%` (100 rooms) simulated energy avoided.

## 19. Business Significance
Provides hotel operators with transparent visibility into vacant-room energy waste, electrical fault risks, and hypothetical tariff savings calculators without claiming guaranteed utility bill reductions.

## 20. Limitations
Simplified steady-state electrical model; synthetic weather/cooling assumptions; statistical anomaly detector sensitivity to uncalibrated 3–5% sensor noise; offline sandbox blocked external UCI dataset download.

## 21. Future Scope
Physical ESP32 MQTT/serial sensor integration behind opto-isolated relays; adaptive noise-calibrated anomaly thresholds; live UCI/Building Data Genome benchmarking.

## 22. Conclusion
The prototype satisfies all functional, safety, explainability, and reproducibility goals for an academic smart-hotel energy management simulator.

## 23. References
See [docs/REFERENCES.md](REFERENCES.md).
