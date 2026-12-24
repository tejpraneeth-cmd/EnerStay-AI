"""Page 3: Electrical Monitoring."""

import pandas as pd
import streamlit as st

from smart_hotel_energy.dashboard.components import build_threshold_timeseries_chart
from smart_hotel_energy.models import SupplyType
from smart_hotel_energy.runtime import SimulationRuntime


def render_electrical_monitoring(rt: SimulationRuntime) -> None:
    """Render AC/DC electrical telemetry, threshold lines, and pre/post protection readings."""
    st.subheader("3. Electrical Monitoring")
    st.caption(
        "Displayed thresholds are software simulation settings (e.g., 207 V–253 V for 230 V AC; "
        "separate limits for 12 V / 24 V DC) and not certified real-world protection limits."
    )

    room_ids = list(rt.hotel.rooms.keys())
    room_id = st.selectbox("Select Room", room_ids, key="elec_room")
    room = rt.hotel.rooms[room_id]
    app_ids = [a.config.appliance_id for a in room.appliances]
    app_id = st.selectbox("Select Appliance", app_ids, key="elec_app")
    appliance = room.get_appliance(app_id)
    cfg = appliance.config

    df = rt.get_history_df()
    app_df = df[df["appliance_id"] == app_id] if not df.empty else pd.DataFrame()
    latest = app_df.iloc[-1] if not app_df.empty else None

    v_label = "AC RMS Voltage" if cfg.supply_type == SupplyType.AC else "DC Voltage"
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric(v_label, f"{latest['voltage_v']:.2f} V" if latest is not None else f"{cfg.rated_voltage_v:.2f} V")
    c2.metric("Current", f"{latest['current_a']:.2f} A" if latest is not None else "0.00 A")
    c3.metric("Real Power", f"{latest['real_power_w']:.2f} W" if latest is not None else "0.00 W")
    if cfg.supply_type == SupplyType.AC:
        app_va = latest["apparent_power_va"] if (latest is not None and pd.notna(latest["apparent_power_va"])) else 0.0
        c4.metric("Apparent Power", f"{app_va:.2f} VA")
        c5.metric("Power Factor", f"{cfg.power_factor:.2f}")
    else:
        c4.metric("Apparent Power", "N/A (DC)")
        c5.metric("Power Factor", "N/A (DC)")

    anomaly_str = latest["electrical_anomaly_status"] if latest is not None else "NORMAL"
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Overvoltage", "ACTIVE" if "OVERVOLTAGE" in anomaly_str else "Normal")
    s2.metric("Undervoltage", "ACTIVE" if "UNDERVOLTAGE" in anomaly_str else "Normal")
    s3.metric("Overcurrent", "ACTIVE" if "OVERCURRENT" in anomaly_str else "Normal")
    s4.metric("Excessive Power", "ACTIVE" if "EXCESSIVE_POWER" in anomaly_str else "Normal")

    if not app_df.empty:
        st.plotly_chart(
            build_threshold_timeseries_chart(
                app_df,
                "voltage_v",
                f"{cfg.name} Voltage Over Time",
                "Voltage (V)",
                upper_limit=cfg.overvoltage_v,
                lower_limit=cfg.undervoltage_v,
            ),
            width="stretch",
        )
        col_i, col_p = st.columns(2)
        with col_i:
            st.plotly_chart(
                build_threshold_timeseries_chart(
                    app_df,
                    "current_a",
                    f"{cfg.name} Current Over Time",
                    "Current (A)",
                    upper_limit=cfg.overcurrent_a,
                ),
                width="stretch",
            )
        with col_p:
            st.plotly_chart(
                build_threshold_timeseries_chart(
                    app_df,
                    "real_power_w",
                    f"{cfg.name} Real Power Over Time",
                    "Power (W)",
                    upper_limit=cfg.excessive_power_w,
                ),
                width="stretch",
            )

        st.markdown("#### Pre-Protection vs Post-Protection Readings")
        prot_df = app_df[app_df["automation_status"].str.contains("PROTECTION_SHUTOFF", na=False)]
        if not prot_df.empty:
            cols_show = [
                "timestamp",
                "appliance_id",
                "pre_protection_voltage_v",
                "pre_protection_current_a",
                "pre_protection_power_w",
                "voltage_v",
                "current_a",
                "real_power_w",
                "electrical_anomaly_status",
                "automation_status",
            ]
            st.dataframe(prot_df[cols_show], width="stretch", hide_index=True)
        else:
            st.info("No protection shutoff events recorded for this appliance yet.")

    st.markdown("#### Active Electrical Faults")
    active = [
        {"Room": r_id, "Appliance": a_id, "Fault Type": f.value}
        for (r_id, a_id, f) in sorted(rt.controller.alert_manager._active_faults)
    ]
    if active:
        st.dataframe(pd.DataFrame(active), width="stretch", hide_index=True)
    else:
        st.success("No active electrical faults.")
