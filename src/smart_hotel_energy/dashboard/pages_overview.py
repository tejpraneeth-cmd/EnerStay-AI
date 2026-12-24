"""Page 1: Hotel Overview."""

from dataclasses import asdict
from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

from smart_hotel_energy.dashboard.components import status_badge
from smart_hotel_energy.runtime import SimulationRuntime


def render_hotel_overview(rt: SimulationRuntime) -> None:
    """Render live KPIs, guided demo mode, room summary, alerts, and overview charts."""
    st.subheader("1. Hotel Overview")

    with st.expander("Guided 5-Minute Live Demonstration (Interactive)", expanded=False):
        st.caption(
            "Run each step in sequence during a live presentation. "
            "Every button executes the real simulation, protection, and automation engines."
        )
        d1, d2, d3, d4, d5 = st.columns(5)
        if d1.button("1. Advance 3 Steps", width="stretch"):
            for _ in range(3):
                rt.step_once()
            st.rerun()
        if d2.button("2. Vacant Saving", width="stretch"):
            st.success(rt.apply_predefined_scenario("8. Essential equipment protection"))
            st.rerun()
        if d3.button("3. AC Overvoltage", width="stretch"):
            st.warning(rt.apply_predefined_scenario("3. AC overvoltage"))
            st.rerun()
        if d4.button("4. Fault Recovery", width="stretch"):
            st.info(rt.apply_predefined_scenario("10. Recovery after electrical faults"))
            st.rerun()
        if d5.button("5. Reset Demo", width="stretch"):
            rt.reset()
            st.rerun()

    latest = rt.get_latest_records()
    total_power_kw = sum(r.real_power_w for r in latest) / 1000.0
    total_energy_kwh = rt.accumulator.get_total_energy_kwh()
    total_cost_inr = rt.accumulator.get_total_cost_inr()

    occupied_rooms = sum(1 for r in rt.hotel.rooms.values() if r.occupancy_sensor.is_occupied)
    unoccupied_rooms = rt.hotel.room_count - occupied_rooms
    active_faults = len(rt.controller.alert_manager._active_faults)
    ml_anom_count = len(rt.last_appliance_anomalies)
    saving_actions = len([e for e in rt.controller.events if e.priority != 1])

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Instantaneous Power", f"{total_power_kw:.3f} kW")
    c2.metric("Cumulative Energy", f"{total_energy_kwh:.4f} kWh")
    c3.metric("Estimated Cost", f"₹{total_cost_inr:.2f}")
    c4.metric("Active Electrical Faults", str(active_faults))

    c5, c6, c7, c8 = st.columns(4)
    c5.metric("Rooms (Occ / Vac)", f"{occupied_rooms} / {unoccupied_rooms}")
    c6.metric("ML Anomalies (Latest)", str(ml_anom_count))
    c7.metric("Energy-Saving Actions", str(saving_actions))
    if rt.last_predicted_next_1h_kwh is not None:
        c8.metric("Next-1h Forecast", f"{rt.last_predicted_next_1h_kwh:.2f} kWh")
    else:
        c8.metric("Next-1h Forecast", "N/A (Warm-up)")

    st.caption(
        f"**Simulated Clock:** `{rt.sim_clock.strftime('%Y-%m-%d %H:%M:%S')}` | "
        f"**Wall Clock:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}` | "
        f"**Steps:** `{rt.step_count}` | **Speed:** `{rt.config.simulation_speed:.1f}x` | "
        f"**Mode:** `{rt.mode.value}`"
    )

    if active_faults > 0:
        st.markdown(status_badge("ELECTRICAL FAULT ACTIVE", "fault"), unsafe_allow_html=True)
    elif ml_anom_count > 0 or rt.controller.alert_manager.alerts:
        st.markdown(status_badge("WARNINGS / ANOMALIES LOGGED", "warning"), unsafe_allow_html=True)
    else:
        st.markdown(status_badge("ALL SYSTEMS NORMAL", "normal"), unsafe_allow_html=True)

    df = rt.get_history_df()
    col_left, col_right = st.columns(2)

    with col_left:
        room_rows = [
            {"Room": room.name, "Energy (kWh)": rt.accumulator.get_room_energy_kwh(room.room_id)}
            for room in list(rt.hotel.rooms.values())[:25]
        ]
        fig_rooms = px.bar(
            room_rows,
            x="Room",
            y="Energy (kWh)",
            title="Room-Level Cumulative Energy (kWh)",
            color_discrete_sequence=["#1565c0"],
        )
        fig_rooms.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig_rooms, width="stretch")

    with col_right:
        if not df.empty:
            hotel_power = (
                df.groupby("timestamp", as_index=False)["real_power_w"]
                .sum()
                .assign(power_kw=lambda d: d["real_power_w"] / 1000.0)
            )
            fig_power = px.line(
                hotel_power,
                x="timestamp",
                y="power_kw",
                title="Hotel-Level Power Consumption Over Time (kW)",
                labels={"timestamp": "Simulated Time", "power_kw": "Power (kW)"},
            )
            fig_power.update_layout(height=300, margin=dict(l=20, r=20, t=40, b=20))
            st.plotly_chart(fig_power, width="stretch")
        else:
            st.info("Start or step the simulation to view hotel power over time.")

    st.markdown("#### Room-Level Intelligent Summary")
    summaries = rt.get_room_summaries()
    if summaries:
        st.dataframe(pd.DataFrame([asdict(s) for s in summaries[:25]]), width="stretch", hide_index=True)

    st.markdown("#### Recent Alerts")
    recent_alerts = rt.controller.alert_manager.alerts[-5:][::-1]
    if recent_alerts:
        for alert in recent_alerts:
            st.warning(f"`{alert.timestamp.strftime('%H:%M:%S')}` — {alert.message}")
    else:
        st.success("No electrical alerts recorded yet.")
