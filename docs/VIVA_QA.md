# Viva Preparation — 30 Questions & Answers

1. **Q: Why separate AC and DC power formulas?**
   A: DC power is $P = V \times I$, whereas single-phase AC real power requires power factor: $P = V_{\text{rms}} \times I_{\text{rms}} \times \text{PF}$.
2. **Q: Why does an AC appliance also have apparent power (VA)?**
   A: Inductive loads like AC compressors draw reactive current; apparent power $S = V_{\text{rms}} \times I_{\text{rms}}$ sizes wiring/breakers while real power (W) bills energy.
3. **Q: How is energy (kWh) calculated from power (W)?**
   A: $E_{\text{kWh}} = (P_{\text{W}} / 1000) \times (\Delta t_{\text{seconds}} / 3600)$, using actual elapsed simulation time.
4. **Q: How do you prevent duplicate energy accumulation?**
   A: `EnergyAccumulator` tracks the last timestamp per `(room_id, appliance_id)` and returns `0.0` kWh on duplicate timestamps and raises `ValueError` on out-of-order timestamps.
5. **Q: Why are 12 V DC and 230 V AC limits configured separately?**
   A: A ±10% band around 12 V (10.8–13.2 V) is completely different from 230 V (207–253 V); sharing limits would break protection.
6. **Q: Why preserve both pre-protection and post-protection readings?**
   A: Post-protection reads `0 A / 0 W` because the appliance tripped OFF; preserving pre-protection records shows the exact fault voltage/current that caused the trip.
7. **Q: Can manual override bypass electrical fault protection?**
   A: No. Priority 1 (fault protection) overrides Priority 3 (manual override) for safety.
8. **Q: Why are essential appliances protected from routine shutoff?**
   A: Safety lighting and reception equipment (`is_essential=True`) must stay ON even when rooms are vacant.
9. **Q: Why include a minimum AC restart interval?**
   A: Rapidly cycling an AC compressor damages the motor/compressor; `min_ac_restart_seconds` enforces a cooldown.
10. **Q: Why not turn off occupied-room AC when consumption is high?**
    A: Guest comfort is prioritized; high consumption in an occupied room triggers an alert, not an automatic shutoff.
11. **Q: How is the baseline-vs-managed savings comparison kept fair?**
    A: Both runs use identical occupancy, weather, faults, random seed, and Priority 1 fault protection; only routine occupancy saving differs.
12. **Q: Why is `ContextualZScoreDetector` called statistical rather than ML?**
    A: It computes per-category mean and standard deviation of normalized residuals without iterative gradient or tree-based learning.
13. **Q: Why did hotel-level Isolation Forest have low recall (`0.0411`) in Phase 4?**
    A: A single appliance fault (~200 W) is tiny compared to 22-room aggregate load (~15 kW) and gets masked by normal occupancy noise.
14. **Q: How did Phase 5 solve that?**
    A: By normalizing power by each appliance's rated power and evaluating residuals per appliance category, achieving `0.9552` recall and `0.9771` F1 on clean test data.
15. **Q: What happened in the Phase 6 noisy stress test?**
    A: Under 3–5% uncalibrated sensor noise, recall stayed >96% (`0` missed events) but precision dropped (`0.036–0.074`) because `2.5 * sigma` was tuned on clean 2% data.
16. **Q: Which ML model won forecasting and why?**
    A: `HistGradientBoostingRegressor` achieved the lowest validation MAE across 20, 50, and 100-room configurations.
17. **Q: How do you prevent target leakage in forecasting?**
    A: All 17 features use calendar time or `shift(>=1)` lagged values; the target sums `t+1..t+4`; splits are chronological with 4-step purge gaps.
18. **Q: Why not use simultaneous voltage, current, and PF to forecast energy?**
    A: That would only recompute $P = V \cdot I \cdot \text{PF}$ at the current instant, not forecast future energy.
19. **Q: Why enforce hotel-size and sampling-interval compatibility?**
    A: A model trained on 22 rooms at 900s intervals cannot validly predict 102 rooms or 60s intervals without retraining.
20. **Q: What happens if the ML model file is missing or corrupt?**
    A: `load_model_bundle` returns `None`, forecasts show unavailable, and the simulator and electrical protection continue working normally.
21. **Q: Why use a bounded `deque(maxlen=5000)` alongside `complete_history_csv`?**
    A: Bounded `deque` keeps Streamlit chart rendering fast and memory-safe (~2–11 MB), while chunked CSV preserves complete records.
22. **Q: How does Streamlit avoid blocking `while True` loops?**
    A: `@st.fragment(run_every=2.0)` triggers non-blocking periodic ticks only when `status == RUNNING`.
23. **Q: How is simulation time separated from wall-clock time?**
    A: `sim_clock` advances by `sampling_interval_seconds` per step only when `step_once()` executes, freezing completely when paused.
24. **Q: Why does historical replay not change total energy?**
    A: Replay loads into an isolated `replay_df` and never calls `EnergyAccumulator` or `AutomationController`.
25. **Q: What does `MockESP32Adapter` validate?**
    A: Required JSON fields, finite non-negative numbers, known device/room/appliance IDs, duplicates, out-of-order timestamps, stale readings, and connection loss.
26. **Q: Can `MockESP32Adapter` switch real mains circuits?**
    A: No. It is a software-only interface test; real switching requires certified opto-isolated relays and electrical engineering approval.
27. **Q: What is the purpose of `requirements-lock.txt`?**
    A: Pins exact tested package versions without machine-specific paths for reproducible installation in fresh Python 3.12 environments.
28. **Q: Why is the UCI public dataset benchmark kept separate?**
    A: Residential appliance data cannot validate hotel occupancy dynamics or appliance-level voltage faults.
29. **Q: What is the difference between `AppTest` and browser verification?**
    A: `AppTest` tests Streamlit script logic/state headlessly in pytest, while browser verification tests actual rendering, layout, and user clicks in a live browser.
30. **Q: What are the top limitations of this prototype?**
    A: Simplified steady-state electrical model, synthetic weather/cooling assumptions, noise sensitivity in uncalibrated Z-score thresholds, and no physical hardware connected yet.
