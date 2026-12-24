"""Page 9: AI Forecasting and Recommendations."""

from dataclasses import asdict
import pandas as pd
import plotly.express as px
import streamlit as st

from smart_hotel_energy.ml.data_generator import generate_historical_datasets
from smart_hotel_energy.ml.trainer import DEFAULT_MODEL_PATH, train_and_evaluate
from smart_hotel_energy.runtime import SimulationRuntime


def render_ai_forecasting(rt: SimulationRuntime) -> None:
    """Render ML forecasting, compatibility checks, appliance anomalies, and recommendations."""
    st.subheader("9. AI Forecasting and Recommendations")
    st.caption(
        "Forecasts use strictly lagged historical features (no future target leakage). "
        "Deterministic electrical fault protection operates independently of ML."
    )

    bundle = rt.predictor.bundle
    latest = rt.get_latest_records()
    curr_kw = sum(r.real_power_w for r in latest) / 1000.0
    is_compat, compat_msg = rt.predictor.check_compatibility(
        rt.hotel.room_count, rt.config.sampling_interval_seconds
    )

    if bundle is not None:
        st.info(
            f"**Selected Forecasting Model:** `{bundle.selected_model_name}` | "
            f"**Model Version:** `v{bundle.model_version}` | "
            f"**Dataset Version:** `{bundle.dataset_version}` | "
            f"**Trained Scale:** `{bundle.trained_total_rooms} rooms @ {bundle.trained_sampling_interval_seconds}s`"
        )
    else:
        st.info("**Selected Forecasting Model:** Not Loaded")

    m3, m4 = st.columns(2)
    m3.metric("Current Hotel Load", f"{curr_kw:.3f} kW")
    if rt.last_predicted_next_1h_kwh is not None:
        est_cost = rt.last_predicted_next_1h_kwh * rt.tariff.rate_inr_per_kwh
        m4.metric("Next-1h Forecast (4 steps)", f"{rt.last_predicted_next_1h_kwh:.3f} kWh (₹{est_cost:.2f})")
    else:
        m4.metric("Next-1h Forecast", "Disabled / Warm-up")

    if not is_compat:
        st.warning(
            f"**Forecast Disabled ({compat_msg})** — Simulation and deterministic electrical "
            "protection continue normally. Configure a matching hotel size (20, 50, or 100 guest rooms) "
            "and 900s interval in Settings, or train a matching model below."
        )
    elif rt.last_prediction_status != "OK":
        st.info(f"Forecast Status: {rt.last_prediction_status}")
        if st.button("Preload 20 Warm-up Steps"):
            rt.preload_warmup_history(20)
            st.rerun()

    # Appliance-level & Hotel-level ML Anomaly status
    st.markdown("#### Appliance-Level ML Anomaly Alerts")
    if rt.last_appliance_anomalies:
        st.warning(f"Detected {len(rt.last_appliance_anomalies)} appliance-level consumption anomaly(ies) on latest step:")
        st.dataframe(pd.DataFrame(rt.last_appliance_anomalies), width="stretch", hide_index=True)
    else:
        st.success("No appliance-level ML consumption anomalies flagged on latest step.")

    st.markdown("#### Live Forecasts & Prediction History")
    if rt.prediction_history:
        pred_df = pd.DataFrame(list(rt.prediction_history))
        fig = px.line(
            pred_df,
            x="timestamp",
            y="predicted_next_1h_kwh",
            title="Next-1h Predicted Hotel Energy (kWh) Over Simulation Time",
            labels={"timestamp": "Forecast Origin", "predicted_next_1h_kwh": "Predicted Next-1h (kWh)"},
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(pred_df.tail(10), width="stretch", hide_index=True)
    else:
        st.info("Advance simulation past warm-up (17+ steps) with a compatible model to record live forecasts.")

    st.markdown("#### Intelligent Energy-Saving Recommendations (Deduplicated)")
    recs = rt.get_recommendations()
    if recs:
        st.dataframe(pd.DataFrame([asdict(r) for r in recs]), width="stretch", hide_index=True)
    else:
        st.info("No active energy-saving recommendations at the current simulation step.")

    if bundle is not None:
        st.markdown("#### Model Comparison & Evaluation (Held-Out Validation / Test)")
        val_df = pd.DataFrame([asdict(m) for m in bundle.validation_metrics])
        st.dataframe(val_df, width="stretch", hide_index=True)

        t1, t2 = st.columns(2)
        with t1:
            st.markdown("**Forecasting Test Metrics**")
            st.json(asdict(bundle.test_metrics))
        with t2:
            st.markdown("**Appliance-Level Anomaly Detector Metrics**")
            if bundle.appliance_anomaly_metrics is not None:
                st.json(asdict(bundle.appliance_anomaly_metrics))
            else:
                st.json(asdict(bundle.anomaly_metrics))

    with st.expander("Train / Reload Compatible ML Model"):
        c1, c2, c3 = st.columns(3)
        tr_days = c1.number_input("Training Days", min_value=14, max_value=180, value=30)
        tr_rooms = c2.number_input("Guest Rooms", min_value=3, max_value=100, value=max(3, rt.hotel.room_count - 2))
        tr_seed = c3.number_input("Seed", min_value=0, max_value=99999, value=42)

        b1, b2 = st.columns(2)
        if b1.button("Generate & Train Model"):
            with st.spinner("Generating synthetic historical data and training models..."):
                df_hist, meta, _, _ = generate_historical_datasets(
                    num_days=int(tr_days),
                    num_guest_rooms=int(tr_rooms),
                    sampling_interval_seconds=rt.config.sampling_interval_seconds,
                    seed=int(tr_seed),
                    save_appliance_csv=False,
                )
                bundle_new, saved_path = train_and_evaluate(
                    hotel_df=df_hist,
                    trained_total_rooms=meta.total_rooms,
                    dataset_version=meta.dataset_version,
                    seed=int(tr_seed),
                    output_model_path=DEFAULT_MODEL_PATH,
                    sampling_interval_seconds=rt.config.sampling_interval_seconds,
                )
                rt.reload_predictor(str(saved_path))
            st.success(f"Trained & loaded {bundle_new.selected_model_name} (Test R²={bundle_new.test_metrics.r2}).")
            st.rerun()
        if b2.button("Reload Size-Matched Model Artifact"):
            loaded = rt.reload_predictor(str(DEFAULT_MODEL_PATH))
            if loaded:
                st.success("Reloaded local model artifact.")
                st.rerun()
            else:
                st.error(f"No valid model artifact found at {DEFAULT_MODEL_PATH}.")
