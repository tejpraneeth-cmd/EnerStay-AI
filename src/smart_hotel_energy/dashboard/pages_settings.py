"""Page 8: Settings and Reports."""

import pandas as pd
import streamlit as st

from smart_hotel_energy.runtime import RuntimeConfig, SimulationRuntime


def render_settings_and_reports(rt: SimulationRuntime) -> None:
    """Render validated hotel/simulation configuration and downloadable simulated CSV reports."""
    st.subheader("8. Settings and Reports")

    with st.form("settings_form"):
        c1, c2, c3 = st.columns(3)
        hotel_name = c1.text_input("Hotel Name", value=rt.config.hotel_name)
        use_default = c2.checkbox("Use Default 5-Zone Hotel", value=rt.config.use_default_hotel)
        num_guest = c3.number_input("Guest Rooms (when custom)", min_value=1, max_value=200, value=rt.config.num_guest_rooms)

        c4, c5, c6 = st.columns(3)
        tariff = c4.number_input("Electricity Tariff (INR/kWh)", min_value=0.0, max_value=100.0, value=rt.config.tariff_inr_per_kwh)
        sim_speed = c5.number_input("Simulation Speed (x)", min_value=0.5, max_value=60.0, value=rt.config.simulation_speed)
        interval_s = c6.number_input("Sampling Interval (s)", min_value=1, max_value=3600, value=rt.config.sampling_interval_seconds)

        c7, c8, c9 = st.columns(3)
        seed = c7.number_input("Random Seed", min_value=0, max_value=999999, value=rt.config.seed)
        vac_delay = c8.number_input("Vacancy Delay (s)", min_value=0, max_value=3600, value=rt.config.vacancy_delay_seconds)
        rec_delay = c9.number_input("Recovery Delay (s)", min_value=0, max_value=3600, value=rt.config.recovery_delay_seconds)

        submitted = st.form_submit_button("Apply Settings & Reset Simulation", type="primary")
        if submitted:
            try:
                new_cfg = RuntimeConfig(
                    hotel_name=hotel_name,
                    use_default_hotel=use_default,
                    num_guest_rooms=int(num_guest),
                    tariff_inr_per_kwh=float(tariff),
                    simulation_speed=float(sim_speed),
                    sampling_interval_seconds=int(interval_s),
                    seed=int(seed),
                    vacancy_delay_seconds=int(vac_delay),
                    recovery_delay_seconds=int(rec_delay),
                    min_ac_restart_seconds=rt.config.min_ac_restart_seconds,
                    enable_automation=rt.config.enable_automation,
                    model_path=rt.config.model_path,
                    complete_history_csv=rt.config.complete_history_csv,
                )
                rt.reset(new_cfg)
                st.session_state["selected_room_id"] = next(iter(rt.hotel.rooms.keys()))
                st.success("Settings validated and simulation reset.")
                st.rerun()
            except ValueError as exc:
                st.error(f"Invalid configuration: {exc}")

    st.markdown("#### Downloadable Simulated CSV Reports")
    df_hist = rt.get_history_df()
    st.caption(
        f"Recent Chart History Buffer: **{len(rt.history)}** / {rt.config.max_history_records} records | "
        f"Complete Simulated Records Processed: **{rt.complete_record_count}**. "
        "All exported measurements are explicitly tagged as simulated."
    )

    r1, r2, r3 = st.columns(3)
    with r1:
        if not df_hist.empty:
            st.download_button(
                "Electrical Readings CSV",
                data=df_hist.to_csv(index=False).encode("utf-8"),
                file_name="simulated_electrical_readings.csv",
                mime="text/csv",
                width="stretch",
            )
    with r2:
        energy_rows = [
            {
                "room_id": r_id,
                "energy_kwh": rt.accumulator.get_room_energy_kwh(r_id),
                "estimated_cost_inr": round(rt.accumulator.get_room_energy_kwh(r_id) * rt.tariff.rate_inr_per_kwh, 4),
                "is_simulated": True,
            }
            for r_id in rt.hotel.rooms
        ]
        st.download_button(
            "Energy Totals CSV",
            data=pd.DataFrame(energy_rows).to_csv(index=False).encode("utf-8"),
            file_name="simulated_energy_consumption.csv",
            mime="text/csv",
            width="stretch",
        )
    with r3:
        faults_df = pd.DataFrame([vars(a) for a in rt.controller.alert_manager.alerts])
        st.download_button(
            "Electrical Faults CSV",
            data=faults_df.to_csv(index=False).encode("utf-8"),
            file_name="simulated_electrical_faults.csv",
            mime="text/csv",
            width="stretch",
        )

    r4, r5 = st.columns(2)
    with r4:
        events_df = pd.DataFrame([vars(e) for e in rt.controller.events])
        st.download_button(
            "Automation Events CSV",
            data=events_df.to_csv(index=False).encode("utf-8"),
            file_name="simulated_automation_events.csv",
            mime="text/csv",
            width="stretch",
        )
    with r5:
        cmp = st.session_state.get("last_savings_comparison")
        cmp_df = pd.DataFrame([vars(cmp)]) if cmp is not None else pd.DataFrame([{"note": "Run Savings Analysis first", "is_simulated": True}])
        st.download_button(
            "Savings Comparison CSV",
            data=cmp_df.to_csv(index=False).encode("utf-8"),
            file_name="simulated_savings_comparison.csv",
            mime="text/csv",
            width="stretch",
        )
