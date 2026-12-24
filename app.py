r"""Root Streamlit entry point for the Smart Hotel Energy Monitoring Dashboard.

Run from project root:
    .\.venv\Scripts\python.exe -m streamlit run app.py
"""

import streamlit as st

from smart_hotel_energy.dashboard.components import render_simulation_banner
from smart_hotel_energy.dashboard.pages_alerts import render_alerts_and_events
from smart_hotel_energy.dashboard.pages_analytics import render_energy_analytics
from smart_hotel_energy.dashboard.pages_control import render_appliance_control
from smart_hotel_energy.dashboard.pages_electrical import render_electrical_monitoring
from smart_hotel_energy.dashboard.pages_ml import render_ai_forecasting
from smart_hotel_energy.dashboard.pages_overview import render_hotel_overview
from smart_hotel_energy.dashboard.pages_savings import render_savings_analysis
from smart_hotel_energy.dashboard.pages_settings import render_settings_and_reports
from smart_hotel_energy.dashboard.pages_simulator import render_hotel_simulator
from smart_hotel_energy.dashboard.state import SECTIONS, get_runtime, init_session_state
from smart_hotel_energy.runtime import RuntimeStatus

st.set_page_config(
    page_title="Smart Hotel Energy Monitoring (Simulated)",
    layout="wide",
)

init_session_state()
rt = get_runtime()

st.title("AI-Based Smart Hotel Energy Monitoring & Power Management")
render_simulation_banner()

with st.sidebar:
    st.header("Navigation")
    section = st.radio("Go to Section", SECTIONS, key="selected_section")

    st.divider()
    st.header("Simulation Runtime")
    st.markdown(f"**Status:** `{rt.status.value}` | **Step:** `{rt.step_count}`")
    st.caption(f"Sim Clock: `{rt.sim_clock.strftime('%Y-%m-%d %H:%M:%S')}`")

    b1, b2 = st.columns(2)
    if b1.button("Start", width="stretch", disabled=(rt.status == RuntimeStatus.RUNNING)):
        rt.start()
        rt.step_once()
        st.rerun()
    if b2.button("Pause", width="stretch", disabled=(rt.status != RuntimeStatus.RUNNING)):
        rt.pause()
        st.rerun()

    b3, b4 = st.columns(2)
    if b3.button("Resume", width="stretch", disabled=(rt.status != RuntimeStatus.PAUSED)):
        rt.resume()
        st.rerun()
    if b4.button("Stop", width="stretch", disabled=(rt.status == RuntimeStatus.STOPPED)):
        rt.stop()
        st.rerun()

    if st.button("Advance 1 Step", width="stretch"):
        rt.step_once()
        st.rerun()

    if not st.session_state["confirm_reset"]:
        if st.button("Reset Simulation", width="stretch"):
            st.session_state["confirm_reset"] = True
            st.rerun()
    else:
        st.warning("Confirm reset? All simulation history will be cleared.")
        r1, r2 = st.columns(2)
        if r1.button("Confirm Reset", type="primary", width="stretch"):
            rt.reset()
            st.session_state["confirm_reset"] = False
            st.rerun()
        if r2.button("Cancel", width="stretch"):
            st.session_state["confirm_reset"] = False
            st.rerun()


PAGE_RENDERERS = {
    "Hotel Overview": render_hotel_overview,
    "Hotel Simulator": render_hotel_simulator,
    "Electrical Monitoring": render_electrical_monitoring,
    "Appliance Control": render_appliance_control,
    "Energy Analytics": render_energy_analytics,
    "Savings Analysis": render_savings_analysis,
    "Alerts and Events": render_alerts_and_events,
    "Settings and Reports": render_settings_and_reports,
    "AI Forecasting and Recommendations": render_ai_forecasting,
}


@st.fragment(run_every=2.0 if rt.status == RuntimeStatus.RUNNING else None)
def render_active_page() -> None:
    if rt.status == RuntimeStatus.RUNNING:
        rt.tick_if_running()
    PAGE_RENDERERS[section](rt)


render_active_page()
