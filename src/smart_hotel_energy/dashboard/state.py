"""Streamlit session state management for the SimulationRuntime."""

import streamlit as st

from smart_hotel_energy.runtime import RuntimeConfig, SimulationRuntime

SECTIONS: tuple[str, ...] = (
    "Hotel Overview",
    "Hotel Simulator",
    "Electrical Monitoring",
    "Appliance Control",
    "Energy Analytics",
    "Savings Analysis",
    "Alerts and Events",
    "Settings and Reports",
    "AI Forecasting and Recommendations",
)


def init_session_state() -> None:
    """Initialize persistent dashboard state across Streamlit reruns."""
    if "runtime" not in st.session_state:
        st.session_state["runtime"] = SimulationRuntime(RuntimeConfig())
    if "selected_section" not in st.session_state:
        st.session_state["selected_section"] = SECTIONS[0]
    if "selected_room_id" not in st.session_state:
        rt: SimulationRuntime = st.session_state["runtime"]
        st.session_state["selected_room_id"] = next(iter(rt.hotel.rooms.keys()))
    if "confirm_reset" not in st.session_state:
        st.session_state["confirm_reset"] = False
    if "last_savings_comparison" not in st.session_state:
        st.session_state["last_savings_comparison"] = None


def get_runtime() -> SimulationRuntime:
    """Return the active SimulationRuntime from session state."""
    init_session_state()
    return st.session_state["runtime"]
