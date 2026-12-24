"""Page 7: Alerts and Events."""

import pandas as pd
import streamlit as st

from smart_hotel_energy.models import AnomalyType
from smart_hotel_energy.runtime import SimulationRuntime


def render_alerts_and_events(rt: SimulationRuntime) -> None:
    """Render categorized alert and event views with filtering and CSV export."""
    st.subheader("7. Alerts and Events")

    alerts = rt.controller.alert_manager.alerts
    events = rt.controller.events
    occ_events = [e for r in rt.hotel.rooms.values() for e in r.occupancy_sensor.events]
    manual_reqs = rt.manual_requests

    fault_rows = [
        {
            "Timestamp": a.timestamp,
            "Room ID": a.room_id,
            "Appliance ID": a.appliance_id,
            "Event Type": a.alert_type.value,
            "Severity": "HIGH",
            "Readings": f"V={a.voltage_v}V, I={a.current_a}A, P={a.real_power_w}W",
            "Reason": a.message,
            "Action Taken": "Simulated Protection / Alert",
            "Status": "ACTIVE" if rt.controller.alert_manager.is_fault_active(a.room_id, a.appliance_id, a.alert_type) else "RESOLVED",
        }
        for a in alerts
        if a.alert_type != AnomalyType.EXCESSIVE_POWER
    ]
    excessive_rows = [
        {
            "Timestamp": a.timestamp,
            "Room ID": a.room_id,
            "Appliance ID": a.appliance_id,
            "Event Type": a.alert_type.value,
            "Severity": "WARNING",
            "Readings": f"P={a.real_power_w}W",
            "Reason": a.message,
            "Action Taken": "Alert Only (Occupied Comfort Preserved)",
            "Status": "ACTIVE" if rt.controller.alert_manager.is_fault_active(a.room_id, a.appliance_id, a.alert_type) else "RESOLVED",
        }
        for a in alerts
        if a.alert_type == AnomalyType.EXCESSIVE_POWER
    ]
    occ_rows = [
        {
            "Timestamp": e.timestamp,
            "Room ID": e.room_id,
            "Appliance ID": "-",
            "Event Type": "OCCUPANCY_CHANGE",
            "Severity": "INFO",
            "Readings": f"{e.previous_state} -> {e.new_state}",
            "Reason": e.reason,
            "Action Taken": "Updated Room Occupancy",
            "Status": "COMPLETED",
        }
        for e in occ_events
    ]
    auto_rows = [
        {
            "Timestamp": e.timestamp,
            "Room ID": e.room_id,
            "Appliance ID": e.appliance_id,
            "Event Type": "AUTO_ENERGY_SAVING",
            "Severity": "INFO",
            "Readings": f"{e.previous_state} -> {e.new_state}",
            "Reason": e.reason,
            "Action Taken": "Simulated Switch",
            "Status": "COMPLETED",
        }
        for e in events
        if e.priority != 1
    ]
    prot_rows = [
        {
            "Timestamp": e.timestamp,
            "Room ID": e.room_id,
            "Appliance ID": e.appliance_id,
            "Event Type": "SIMULATED_PROTECTION",
            "Severity": "HIGH",
            "Readings": f"{e.previous_state} -> {e.new_state}",
            "Reason": e.reason,
            "Action Taken": "Simulated Protective Shutoff",
            "Status": "COMPLETED",
        }
        for e in events
        if e.priority == 1
    ]
    manual_rows = [
        {
            "Timestamp": m.timestamp,
            "Room ID": m.room_id,
            "Appliance ID": m.appliance_id,
            "Event Type": "MANUAL_CONTROL",
            "Severity": "INFO" if m.accepted else "WARNING",
            "Readings": f"Requested={'ON' if m.requested_state else 'OFF'}",
            "Reason": m.reason,
            "Action Taken": "Accepted" if m.accepted else "Blocked",
            "Status": "COMPLETED" if m.accepted else "BLOCKED",
        }
        for m in manual_reqs
    ]

    tabs = st.tabs(
        [
            f"Electrical Faults ({len(fault_rows)})",
            f"Excessive Consumption ({len(excessive_rows)})",
            f"Occupancy Changes ({len(occ_rows)})",
            f"Energy-Saving Actions ({len(auto_rows)})",
            f"Protective Actions ({len(prot_rows)})",
            f"Manual Requests ({len(manual_rows)})",
        ]
    )
    datasets = [fault_rows, excessive_rows, occ_rows, auto_rows, prot_rows, manual_rows]
    names = ["electrical_faults", "excessive_consumption", "occupancy_changes", "auto_actions", "protective_actions", "manual_requests"]

    for tab, rows, name in zip(tabs, datasets, names):
        with tab:
            if rows:
                df_tab = pd.DataFrame(rows)
                st.dataframe(df_tab, width="stretch", hide_index=True)
                st.download_button(
                    f"Download {name}.csv (Simulated)",
                    data=df_tab.to_csv(index=False).encode("utf-8"),
                    file_name=f"simulated_{name}.csv",
                    mime="text/csv",
                )
            else:
                st.info("No events in this category yet.")
