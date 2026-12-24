"""Page 6: Savings Analysis."""

from datetime import datetime
import pandas as pd
import plotly.express as px
import streamlit as st

from smart_hotel_energy.hotel import create_default_hotel, create_scalable_hotel
from smart_hotel_energy.runtime import SimulationRuntime
from smart_hotel_energy.savings import (
    calculate_monthly_savings_estimate,
    compute_detailed_savings_breakdown,
    run_baseline_vs_managed_simulation,
)
from smart_hotel_energy.tariff import TariffConfig


def render_savings_analysis(rt: SimulationRuntime) -> None:
    """Render fair baseline-vs-managed comparison, breakdowns, and monthly calculator."""
    st.subheader("6. Savings Analysis")
    st.info(
        "All savings figures are **simulated estimates** only and do not guarantee actual utility bill reductions. "
        "Electrical fault protection runs identically in both baseline and managed simulations."
    )

    st.markdown("#### A. Fair Baseline vs Managed Simulation Comparison")
    sim_steps = st.slider("Comparison Duration (minutes)", min_value=10, max_value=240, value=60, step=10)
    if st.button("Run Baseline vs Managed Comparison", type="primary"):
        def hotel_factory():
            if rt.config.use_default_hotel:
                return create_default_hotel(
                    name=rt.config.hotel_name,
                    vacancy_delay_seconds=rt.config.vacancy_delay_seconds,
                )
            return create_scalable_hotel(
                num_guest_rooms=rt.config.num_guest_rooms,
                include_conference=True,
                include_reception=True,
                vacancy_delay_seconds=rt.config.vacancy_delay_seconds,
            )

        tariff = TariffConfig(rate_inr_per_kwh=rt.config.tariff_inr_per_kwh)
        cmp, base_res, man_res = run_baseline_vs_managed_simulation(
            hotel_factory=hotel_factory,
            start_time=datetime(2026, 1, 1, 8, 0, 0),
            num_steps=sim_steps,
            interval_seconds=60,
            seed=rt.config.seed,
            tariff=tariff,
        )
        breakdown = compute_detailed_savings_breakdown(base_res, man_res, tariff=tariff)
        st.session_state["last_savings_comparison"] = cmp
        st.session_state["last_savings_breakdown"] = breakdown

    cmp = st.session_state.get("last_savings_comparison")
    breakdown = st.session_state.get("last_savings_breakdown")
    if cmp is not None:
        m1, m2 = st.columns(2)
        m1.metric("Baseline Energy", f"{cmp.baseline_energy_kwh:.4f} kWh")
        m2.metric("Managed Energy", f"{cmp.managed_energy_kwh:.4f} kWh")

        m3, m4, m5 = st.columns(3)
        m3.metric("Energy Avoided", f"{cmp.energy_avoided_kwh:.4f} kWh ({cmp.percentage_reduction:.2f}%)")
        m4.metric("Cost Avoided", f"₹{cmp.cost_avoided_inr:.2f}")
        m5.metric("Energy-Saving Actions", str(breakdown.automation_action_count if breakdown else 0))

        fig = px.bar(
            [
                {"Scenario": "Baseline (Fault Protection Only)", "Energy (kWh)": cmp.baseline_energy_kwh},
                {"Scenario": "Managed (Fault + Occupancy Saving)", "Energy (kWh)": cmp.managed_energy_kwh},
            ],
            x="Scenario",
            y="Energy (kWh)",
            title="Simulated Baseline vs Managed Energy (kWh)",
            color="Scenario",
        )
        st.plotly_chart(fig, width="stretch")

        if breakdown is not None:
            t1, t2 = st.tabs(["Room-Level Savings", "Appliance-Level Savings (Top 20)"])
            with t1:
                st.dataframe(pd.DataFrame(breakdown.room_rows[:25]), width="stretch", hide_index=True)
            with t2:
                app_df = pd.DataFrame(breakdown.appliance_rows).sort_values("avoided_kwh", ascending=False).head(20)
                st.dataframe(app_df, width="stretch", hide_index=True)

    st.markdown("#### B. Hypothetical Monthly Savings Calculator")
    st.caption("Separate from the simulation engine above; models configurable per-room projections.")
    c1, c2, c3, c4, c5 = st.columns(5)
    n_rooms = c1.number_input("Participating Rooms", min_value=1, max_value=1000, value=100)
    w_room = c2.number_input("Avoided Power / Room (W)", min_value=0.0, max_value=5000.0, value=700.0)
    hrs_day = c3.number_input("Saving Hours / Day", min_value=0.0, max_value=24.0, value=4.0)
    days_mo = c4.number_input("Days / Month", min_value=1, max_value=31, value=30)
    tariff_val = c5.number_input("Tariff (INR/kWh)", min_value=0.0, max_value=50.0, value=9.0)

    est = calculate_monthly_savings_estimate(
        num_rooms=int(n_rooms),
        avoided_power_w_per_room=float(w_room),
        hours_per_day=float(hrs_day),
        days_per_month=int(days_mo),
        tariff_inr_per_kwh=float(tariff_val),
    )
    e1, e2, e3 = st.columns(3)
    e1.metric("Daily Energy Avoided", f"{est.daily_energy_avoided_kwh:,.2f} kWh")
    e2.metric("Monthly Energy Avoided", f"{est.monthly_energy_avoided_kwh:,.2f} kWh")
    e3.metric("Monthly Cost Avoided", f"₹{est.monthly_cost_avoided_inr:,.2f}")
