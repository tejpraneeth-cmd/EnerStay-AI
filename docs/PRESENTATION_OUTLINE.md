# Presentation Outline & Undergraduate Speaker Notes

1. **Title Slide**: *AI-Based Smart Hotel Energy Monitoring, Voltage Anomaly Detection & Intelligent Power Management System* — "Good morning. My project is a software prototype that monitors hotel electrical loads, protects appliances from voltage faults, saves energy in vacant rooms, and forecasts next-hour electricity demand."
2. **Motivation**: Hotels waste energy in empty rooms and face voltage fluctuations.
3. **Problem Statement**: Need safe, automated energy savings without risking guest comfort or equipment damage.
4. **Research Gap**: Aggregate building models miss individual appliance faults; ML must not replace deterministic electrical protection.
5. **Objectives**: Multi-room AC/DC simulation, fault protection, rule-based automation, ML forecasting, anomaly detection, and dashboard.
6. **Proposed System**: Modular Python package (`smart_hotel_energy`) + 9-page Streamlit dashboard.
7. **System Architecture**: Show Mermaid diagram (`Runtime` → `Hotel/Occupancy/Electrical/Automation` + `ML` + `MockESP32`).
8. **Simulation Methodology**: Virtual sensors with `is_simulated=True`, separate simulation clock, 20/50/100-room scaling.
9. **Electrical Monitoring**: $P = V \cdot I$ (DC) and $P = V_{\text{rms}} \cdot I_{\text{rms}} \cdot \text{PF}$ (AC), with pre/post-protection snapshots.
10. **Machine Learning Methodology**: `HistGradientBoostingRegressor` predicting next-1h kWh from 17 strictly lagged features (70/15/15 purged chronological split).
11. **Anomaly Detection**: Why hotel-level Isolation Forest had `0.0411` recall and how appliance-level `ContextualZScoreDetector` achieved `0.9552` recall / `0.9771` F1.
12. **Automatic Power Management**: 6-priority rule engine (faults > essential > manual override > occupancy > alerts > normal).
13. **Dashboard Demonstration**: Live 5-minute walkthrough (Start, Vacant Saving, AC Overvoltage, AI Forecast, Savings, CSV Export).
14. **Experimental Results**: Test $R^2 = 0.9057$ (20r), $0.9503$ (50r), $0.9683$ (100r); 60+ passing automated tests.
15. **Electricity Savings**: 24h fair comparisons showing 41%–45% simulated energy avoided (clearly labeled as simulated).
16. **Limitations**: Steady-state model, synthetic weather, noise sensitivity in stress tests, no physical hardware yet.
17. **Future Scope**: Isolated ESP32 sensor integration and noise-adaptive anomaly thresholds.
18. **Conclusion**: Reliable, explainable, reproducible academic prototype.
19. **References**: Scikit-learn, Pandas, Streamlit, Plotly, Candanedo et al. (2017).
