"""Page 4: Appliance Control and Automation."""

import pandas as pd
import streamlit as st

from smart_hotel_energy.automation import AutomationConfig
from smart_hotel_energy.runtime import SimulationRuntime


def render_appliance_control(rt: SimulationRuntime) -> None:
    """Render manual ON/OFF controls, occupancy, delays, and automation vs protection logs."""
    st.subheader("4. Appliance Control and Automation")
    st.caption("All switching actions are software-simulated. Electrical fault protection cannot be bypassed.")

    c1, c2, c3, c4 = st.columns(4)
    auto_enabled = c1.toggle(
        "Automatic Energy Saving",
        value=rt.controller.config.enable_routine_energy_saving,
        key="ctrl_auto_toggle",
    )
    vac_delay = c2.number_input(
        "Vacancy Delay (s)",
        min_value=0,
        max_value=3600,
        value=rt.config.vacancy_delay_seconds,
        key="ctrl_vac_delay",
    )
    rec_delay = c3.number_input(
        "Recovery Delay (s)",
        min_value=0,
        max_value=3600,
        value=rt.controller.config.recovery_delay_seconds,
        key="ctrl_rec_delay",
    )
    ac_restart = c4.number_input(
        "Min AC Restart (s)",
        min_value=0,
        max_value=3600,
        value=rt.controller.config.min_ac_restart_seconds,
        key="ctrl_ac_restart",
    )

    if (
        auto_enabled != rt.controller.config.enable_routine_energy_saving
        or vac_delay != rt.config.vacancy_delay_seconds
        or rec_delay != rt.controller.config.recovery_delay_seconds
        or ac_restart != rt.controller.config.min_ac_restart_seconds
    ):
        rt.config.enable_automation = auto_enabled
        rt.config.vacancy_delay_seconds = int(vac_delay)
        rt.config.recovery_delay_seconds = int(rec_delay)
        rt.config.min_ac_restart_seconds = int(ac_restart)
        for r in rt.hotel.rooms.values():
            r.occupancy_sensor.vacancy_delay_seconds = int(vac_delay)
        rt.controller.config = AutomationConfig(
            recovery_delay_seconds=int(rec_delay),
            min_ac_restart_seconds=int(ac_restart),
            re_enable_on_occupied=True,
            enable_routine_energy_saving=auto_enabled,
        )

    room_id = st.selectbox("Select Room", list(rt.hotel.rooms.keys()), key="ctrl_room")
    room = rt.hotel.rooms[room_id]

    rc1, rc2 = st.columns(2)
    with rc1:
        occ = st.toggle("Room Occupied", value=room.occupancy_sensor.is_occupied, key="ctrl_room_occ")
        if occ != room.occupancy_sensor.is_occupied:
            rt.set_room_occupancy(room_id, occ)
            st.rerun()
    with rc2:
        ovr = st.toggle("Manual Override (Routine Saving Off)", value=room.manual_override, key="ctrl_room_ovr")
        if ovr != room.manual_override:
            rt.set_room_manual_override(room_id, ovr)
            st.rerun()

    st.markdown("#### Appliances")
    for app in room.appliances:
        cfg = app.config
        with st.container(border=True):
            a1, a2, a3, a4 = st.columns([3, 2, 2, 2])
            a1.markdown(
                f"**{cfg.name}** (`{cfg.appliance_id}`)\n\n"
                f"Supply: `{cfg.supply_type.value}` | Essential: `{'Yes' if cfg.is_essential else 'No'}`"
            )
            a2.metric("Actual State", "ON" if app.is_enabled else "OFF")
            if a3.button("Request ON", key=f"req_on_{cfg.appliance_id}", width="stretch"):
                ok, msg = rt.request_appliance_state(room_id, cfg.appliance_id, True)
                if ok:
                    st.success(msg)
                else:
                    st.error(f"Blocked: {msg}")
            if a4.button("Request OFF", key=f"req_off_{cfg.appliance_id}", width="stretch"):
                ok, msg = rt.request_appliance_state(room_id, cfg.appliance_id, False)
                if ok:
                    st.info(msg)

    t1, t2 = st.tabs(["Routine Automation Actions", "Simulated Protective Actions"])
    events = rt.controller.events
    with t1:
        routine = [e for e in events if e.priority != 1]
        if routine:
            st.dataframe(pd.DataFrame([vars(e) for e in routine[-25:]]), width="stretch", hide_index=True)
        else:
            st.info("No routine automation events recorded yet.")
    with t2:
        prot = [e for e in events if e.priority == 1]
        if prot:
            st.dataframe(pd.DataFrame([vars(e) for e in prot[-25:]]), width="stretch", hide_index=True)
        else:
            st.info("No simulated protective shutoff events recorded yet.")
