"""Page 5: Energy Analytics."""

import plotly.express as px
import streamlit as st

from smart_hotel_energy.runtime import SimulationRuntime


def render_energy_analytics(rt: SimulationRuntime) -> None:
    """Render interactive Plotly energy and cost analytics with filters."""
    st.subheader("5. Energy Analytics")
    df = rt.get_history_df()
    if df.empty:
        st.info("No simulation history available yet. Start, step, or run an accelerated simulation first.")
        return

    f1, f2, f3 = st.columns(3)
    rooms_sel = f1.multiselect("Filter Rooms", sorted(df["room_id"].unique()), default=[])
    apps_sel = f2.multiselect("Filter Appliance Types", sorted(df["appliance_type"].unique()), default=[])
    anom_sel = f3.multiselect("Filter Anomaly Status", sorted(df["electrical_anomaly_status"].unique()), default=[])

    filtered = df.copy()
    if rooms_sel:
        filtered = filtered[filtered["room_id"].isin(rooms_sel)]
    if apps_sel:
        filtered = filtered[filtered["appliance_type"].isin(apps_sel)]
    if anom_sel:
        filtered = filtered[filtered["electrical_anomaly_status"].isin(anom_sel)]

    if filtered.empty:
        st.warning("No records match the selected filters.")
        return

    c1, c2 = st.columns(2)
    with c1:
        p_time = filtered.groupby("timestamp", as_index=False)["real_power_w"].sum()
        st.plotly_chart(
            px.line(p_time, x="timestamp", y="real_power_w", title="Hotel Power Over Time (W)"),
            width="stretch",
        )
    with c2:
        e_time = (
            filtered.groupby("timestamp", as_index=False)["interval_energy_kwh"]
            .sum()
            .assign(cumulative_kwh=lambda d: d["interval_energy_kwh"].cumsum())
        )
        st.plotly_chart(
            px.area(e_time, x="timestamp", y="cumulative_kwh", title="Cumulative Energy (kWh)"),
            width="stretch",
        )

    c3, c4 = st.columns(2)
    with c3:
        by_room = filtered.groupby("room_id", as_index=False)["interval_energy_kwh"].sum()
        st.plotly_chart(
            px.bar(by_room, x="room_id", y="interval_energy_kwh", title="Room-Level Energy (kWh)"),
            width="stretch",
        )
    with c4:
        by_type = filtered.groupby("appliance_type", as_index=False)["interval_energy_kwh"].sum()
        st.plotly_chart(
            px.pie(by_type, names="appliance_type", values="interval_energy_kwh", title="Energy by Appliance Type (kWh)"),
            width="stretch",
        )

    c5, c6 = st.columns(2)
    with c5:
        by_app = filtered.groupby("appliance_id", as_index=False)["interval_energy_kwh"].sum().head(20)
        st.plotly_chart(
            px.bar(by_app, x="appliance_id", y="interval_energy_kwh", title="Appliance-Level Energy (kWh, Top 20)"),
            width="stretch",
        )
    with c6:
        by_occ = (
            filtered.groupby("occupancy_state", as_index=False)["interval_energy_kwh"]
            .sum()
            .assign(State=lambda d: d["occupancy_state"].map({True: "Occupied", False: "Unoccupied"}))
        )
        st.plotly_chart(
            px.bar(by_occ, x="State", y="interval_energy_kwh", title="Occupied vs Unoccupied Energy (kWh)"),
            width="stretch",
        )

    cost_time = (
        filtered.groupby("timestamp", as_index=False)["interval_energy_kwh"]
        .sum()
        .assign(cumulative_cost_inr=lambda d: d["interval_energy_kwh"].cumsum() * rt.tariff.rate_inr_per_kwh)
    )
    st.plotly_chart(
        px.line(cost_time, x="timestamp", y="cumulative_cost_inr", title="Estimated Cumulative Cost Over Time (INR)"),
        width="stretch",
    )
