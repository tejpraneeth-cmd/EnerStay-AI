"""Command-line demonstration for Phase 2 Smart Hotel Energy Management Engine."""

from datetime import datetime
from pathlib import Path

from .automation import AutomationConfig
from .dataset import export_dataset_csv, generate_timeseries_dataset
from .hotel import create_default_hotel
from .savings import (
    calculate_monthly_savings_estimate,
    run_baseline_vs_managed_simulation,
)
from .tariff import TariffConfig
from .timeseries import FaultInjection


def main() -> None:
    start_time = datetime(2026, 1, 1, 8, 0, 0)
    tariff = TariffConfig(rate_inr_per_kwh=9.0)
    faults = [
        FaultInjection(
            room_id="room_103",
            appliance_id="room_103_ac_1",
            start_step=6,
            end_step=7,
            voltage_multiplier=1.18,
            current_multiplier=1.0,
        )
    ]

    comparison, _, managed = run_baseline_vs_managed_simulation(
        hotel_factory=lambda: create_default_hotel(vacancy_delay_seconds=120),
        start_time=start_time,
        num_steps=15,
        interval_seconds=60,
        seed=42,
        tariff=tariff,
        automation_config=AutomationConfig(
            recovery_delay_seconds=120, min_ac_restart_seconds=180
        ),
        fault_injections=faults,
        variation_pct=0.01,
    )

    # Snapshot of final timestamp across all rooms/appliances
    final_ts = managed.records[-1].timestamp
    final_records = [r for r in managed.records if r.timestamp == final_ts]
    total_hotel_power_w = round(sum(r.real_power_w for r in final_records), 2)

    print("=" * 72)
    print("SMART HOTEL ENERGY MANAGEMENT ENGINE - PHASE 2 CLI DEMO (SIMULATED)")
    print("=" * 72)
    print(f"Final Simulation Timestamp: {final_ts.isoformat()}")
    print("\n--- Room Occupancy & Appliance Readings (Final Step) ---")
    seen_rooms: set[str] = set()
    for rec in final_records:
        if rec.room_id not in seen_rooms:
            seen_rooms.add(rec.room_id)
            occ_label = "OCCUPIED" if rec.occupancy_state else "UNOCCUPIED"
            print(f"\nRoom {rec.room_id} ({rec.room_type}) | Occupancy: {occ_label}")
        state_label = "ON" if rec.appliance_state else "OFF"
        print(
            f"  - {rec.appliance_id:<18} [{rec.supply_type}] "
            f"State={state_label:<3} | V={rec.voltage_v:>6.2f}V | "
            f"I={rec.current_a:>5.2f}A | P={rec.real_power_w:>7.2f}W | "
            f"Status={rec.automation_status}"
        )

    print("\n--- Hotel Totals (Managed Run, Simulated) ---")
    print(f"Total Hotel Instantaneous Power : {total_hotel_power_w:.2f} W")
    print(f"Total Managed Energy Consumed   : {managed.accumulator.get_total_energy_kwh():.6f} kWh")
    print(f"Estimated Electricity Cost      : INR {managed.accumulator.get_total_cost_inr():.4f}")

    alerts = managed.controller.alert_manager.alerts if managed.controller else []
    print(f"\n--- Electrical Alerts ({len(alerts)}) ---")
    for alert in alerts:
        print(f"  * {alert.timestamp.strftime('%H:%M:%S')} | {alert.message}")

    events = managed.controller.events if managed.controller else []
    print(f"\n--- Automation Events ({len(events)}) ---")
    for evt in events:
        print(
            f"  * {evt.timestamp.strftime('%H:%M:%S')} | {evt.room_id}/{evt.appliance_id} | "
            f"{evt.previous_state} -> {evt.new_state} | P{evt.priority}: {evt.reason}"
        )

    print("\n--- Baseline vs Managed Savings (Simulated Estimate) ---")
    print(f"Baseline Energy : {comparison.baseline_energy_kwh:.6f} kWh (INR {comparison.baseline_cost_inr:.4f})")
    print(f"Managed Energy  : {comparison.managed_energy_kwh:.6f} kWh (INR {comparison.managed_cost_inr:.4f})")
    print(f"Energy Avoided  : {comparison.energy_avoided_kwh:.6f} kWh ({comparison.percentage_reduction:.2f}%)")
    print(f"Cost Avoided    : INR {comparison.cost_avoided_inr:.4f}")
    print(f"Note            : {comparison.disclaimer}")

    monthly = calculate_monthly_savings_estimate()
    print("\n--- Illustrative 100-Room Monthly Projection (Simulated) ---")
    print(f"Daily Energy Avoided   : {monthly.daily_energy_avoided_kwh:.2f} kWh")
    print(f"Monthly Energy Avoided : {monthly.monthly_energy_avoided_kwh:.2f} kWh")
    print(f"Monthly Cost Avoided   : INR {monthly.monthly_cost_avoided_inr:.2f}")

    df = generate_timeseries_dataset(
        duration_minutes=10,
        num_rooms=5,
        interval_seconds=60,
        seed=42,
        fault_injections=faults,
    )
    csv_path = export_dataset_csv(df, Path("outputs") / "sample_hotel_timeseries.csv")
    print(f"\n--- Generated Example CSV Dataset: {csv_path} ({len(df)} rows) ---")
    print(df.head(3).to_string(index=False))


if __name__ == "__main__":
    main()
