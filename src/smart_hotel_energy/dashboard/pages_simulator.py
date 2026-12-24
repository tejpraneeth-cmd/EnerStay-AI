"""Page 2: Interactive Hotel Simulator (Live, Accelerated, Predefined Scenarios, Replay)."""

import pandas as pd
import streamlit as st

from smart_hotel_energy.dashboard.components import status_badge
from smart_hotel_energy.dataset import generate_timeseries_dataset
from smart_hotel_energy.models import ScenarioType
from smart_hotel_energy.runtime import PREDEFINED_SCENARIOS, SimulationMode, SimulationRuntime


def render_hotel_simulator(rt: SimulationRuntime) -> None:
    """Render interactive room grid, predefined scenarios, accelerated & replay modes."""
    st.subheader("2. Interactive Hotel Simulator")

    mode_tabs = st.tabs(
        [
            "Interactive Rooms & Scenarios",
            "Accelerated Simulation",
            "Historical Replay (Isolated)",
        ]
    )

    with mode_tabs[0]:
        with st.expander("Predefined Demonstration Scenarios (10 Scenarios)", expanded=False):
            sc1, sc2 = st.columns([3, 1])
            chosen_scen = sc1.selectbox("Select Scenario", PREDEFINED_SCENARIOS, key="predef_scen")
            if sc2.button("Run Scenario", type="primary", width="stretch"):
                msg = rt.apply_predefined_scenario(chosen_scen)
                st.success(msg)
                st.rerun()

        summaries = {s.room_id: s for s in rt.get_room_summaries()}
        latest_by_app = {r.appliance_id: r for r in rt.get_latest_records()}
        rooms = list(rt.hotel.rooms.values())

        display_rooms = rooms[:20]
        if len(rooms) > 20:
            st.caption(f"Showing first 20 of {len(rooms)} rooms in grid. Use the room selector for any room.")

        cols = st.columns(min(5, len(display_rooms)))
        for idx, room in enumerate(display_rooms):
            with cols[idx % len(cols)]:
                s = summaries[room.room_id]
                if s.electrical_fault_count > 0:
                    badge = status_badge("ELECTRICAL FAULT", "fault")
                elif s.ml_anomaly_count > 0:
                    badge = status_badge("ANOMALY", "warning")
                elif s.wastage_flag:
                    badge = status_badge("WASTAGE", "warning")
                else:
                    badge = status_badge("NORMAL", "normal")

                occ_text = "Occupied" if s.is_occupied else "Vacant"
                saving_text = "Override" if room.manual_override else ("Auto" if rt.config.enable_automation else "Off")
                with st.container(border=True):
                    st.markdown(f"**{room.name}**")
                    st.markdown(badge, unsafe_allow_html=True)
                    st.caption(f"{occ_text} | {s.current_power_w:.1f} W\nSaving: {saving_text}")
                    if st.button("Select", key=f"sel_room_{room.room_id}", width="stretch"):
                        st.session_state["selected_room_id"] = room.room_id

        room_ids = list(rt.hotel.rooms.keys())
        default_idx = (
            room_ids.index(st.session_state["selected_room_id"])
            if st.session_state["selected_room_id"] in room_ids
            else 0
        )
        selected_room_id = st.selectbox("Selected Room", room_ids, index=default_idx)
        st.session_state["selected_room_id"] = selected_room_id
        room = rt.hotel.rooms[selected_room_id]

        st.markdown(f"#### Room Details: {room.name} (`{room.room_id}`)")
        ctrl_col1, ctrl_col2, ctrl_col3 = st.columns(3)
        with ctrl_col1:
            occ_new = st.toggle(
                "Room Occupied (Simulated)",
                value=room.occupancy_sensor.is_occupied,
                key=f"occ_toggle_{room.room_id}",
            )
            if occ_new != room.occupancy_sensor.is_occupied:
                rt.set_room_occupancy(room.room_id, occ_new)
                st.rerun()
        with ctrl_col2:
            ovr_new = st.toggle(
                "Manual Override (Skip Routine Saving)",
                value=room.manual_override,
                key=f"ovr_toggle_{room.room_id}",
            )
            if ovr_new != room.manual_override:
                rt.set_room_manual_override(room.room_id, ovr_new)
                st.rerun()
        with ctrl_col3:
            if st.button("Advance 1 Step", key=f"step_room_{room.room_id}"):
                rt.step_once()
                st.rerun()

        app_rows = []
        for app in room.appliances:
            cfg = app.config
            rec = latest_by_app.get(cfg.appliance_id)
            app_rows.append(
                {
                    "Appliance": cfg.name,
                    "Supply": cfg.supply_type.value,
                    "Nominal V": cfg.rated_voltage_v,
                    "Measured V": rec.voltage_v if rec else cfg.rated_voltage_v,
                    "Current (A)": rec.current_a if rec else (cfg.rated_current_a if app.is_enabled else 0.0),
                    "PF": rec.power_factor if (rec and rec.power_factor is not None) else (None if cfg.supply_type.value == "DC" else cfg.power_factor),
                    "Real Power (W)": rec.real_power_w if rec else 0.0,
                    "Energy (kWh)": rt.accumulator.get_appliance_energy_kwh(room.room_id, cfg.appliance_id),
                    "Cost (INR)": round(rt.accumulator.get_appliance_energy_kwh(room.room_id, cfg.appliance_id) * rt.tariff.rate_inr_per_kwh, 4),
                    "Requested": "ON" if (rec.requested_state if rec else app.is_enabled) else "OFF",
                    "Actual": "ON" if app.is_enabled else "OFF",
                    "Anomaly": rec.electrical_anomaly_status if rec else "NORMAL",
                    "Automation": rec.automation_status if rec else "IDLE",
                }
            )
        st.dataframe(
            pd.DataFrame(app_rows),
            width="stretch",
            hide_index=True,
            column_config={"PF": st.column_config.NumberColumn("PF", format="%.2f")},
        )

        st.markdown("##### Manual Scenario / Fault Injection")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            target_scope = st.selectbox(
                "Target",
                ["All Appliances (Shared Supply)"] + [a.config.appliance_id for a in room.appliances],
            )
        with f2:
            scenario_choice = st.selectbox(
                "Scenario",
                ["OVERVOLTAGE", "UNDERVOLTAGE", "OVERCURRENT", "EXCESSIVE_POWER", "COMBINED_FAULT"],
            )
        with f3:
            duration_steps = st.number_input("Duration (steps)", min_value=1, max_value=20, value=3)
        with f4:
            st.write("")
            if st.button("Inject Scenario", type="primary"):
                aid = None if target_scope.startswith("All") else target_scope
                scen = (
                    ScenarioType(scenario_choice)
                    if scenario_choice in ("OVERVOLTAGE", "UNDERVOLTAGE", "OVERCURRENT")
                    else scenario_choice
                )
                rt.inject_fault(room.room_id, aid, scen, duration_steps=int(duration_steps))
                rt.mode = SimulationMode.MANUAL_SCENARIO
                rt.step_once()
                st.success(f"Injected {scenario_choice} on {target_scope} for {duration_steps} step(s).")
                st.rerun()

    with mode_tabs[1]:
        st.markdown("Run fast-forward simulations without waiting in real time. History is bounded in memory.")
        a1, a2 = st.columns(2)
        with a1:
            preset = st.selectbox("Preset Duration", ["1 hour", "24 hours", "7 days", "30 days", "Custom"])
        with a2:
            custom_hours = st.number_input(
                "Duration (hours)",
                min_value=0.5,
                max_value=720.0,
                value=24.0 if preset == "24 hours" else 1.0,
                disabled=(preset != "Custom"),
            )
        preset_map = {"1 hour": 1.0, "24 hours": 24.0, "7 days": 168.0, "30 days": 720.0}
        hours = float(custom_hours) if preset == "Custom" else preset_map[preset]

        if st.button("Run Accelerated Simulation", type="primary"):
            with st.spinner(f"Simulating {hours} hours..."):
                steps = rt.run_accelerated(hours)
            st.success(
                f"Completed {steps} steps ({hours} simulated hours). "
                f"Total energy: {rt.accumulator.get_total_energy_kwh():.4f} kWh."
            )
            st.rerun()

    with mode_tabs[2]:
        st.markdown(
            "**Historical Replay** is strictly isolated from the live simulation. "
            "Replaying data does **not** add energy to the live accumulator or trigger new automation events."
        )
        r1, r2 = st.columns(2)
        with r1:
            if st.button("Generate Sample Replay Dataset (10 min)"):
                df_sample = generate_timeseries_dataset(
                    duration_minutes=10, num_rooms=5, interval_seconds=60, seed=rt.config.seed
                )
                rt.load_replay_dataset(df_sample)
                st.success(f"Loaded {len(df_sample)} simulated replay rows.")
        with r2:
            uploaded = st.file_uploader("Or upload a previously exported CSV", type=["csv"])
            if uploaded is not None:
                df_up = pd.read_csv(uploaded)
                rt.load_replay_dataset(df_up)
                st.success(f"Loaded {len(df_up)} rows from CSV for isolated replay.")

        if rt.replay_df is not None and not rt.replay_df.empty:
            idx = st.slider("Replay Row Window End", min_value=1, max_value=len(rt.replay_df), value=min(15, len(rt.replay_df)))
            st.dataframe(rt.replay_df.iloc[:idx].tail(15), width="stretch", hide_index=True)
