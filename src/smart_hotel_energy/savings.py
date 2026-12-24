"""Baseline-versus-managed energy savings analysis (simulated estimates)."""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from .automation import AutomationConfig, AutomationController
from .hotel import Hotel
from .models import validate_finite_number
from .occupancy import generate_occupancy_schedule
from .tariff import TariffConfig, calculate_electricity_cost
from .timeseries import FaultInjection, SimulationResult, run_time_series_simulation


@dataclass(frozen=True)
class SavingsComparison:
    """Comparison between unmanaged baseline and rule-managed hotel simulation."""

    baseline_energy_kwh: float
    managed_energy_kwh: float
    energy_avoided_kwh: float
    baseline_cost_inr: float
    managed_cost_inr: float
    cost_avoided_inr: float
    percentage_reduction: float
    is_simulated: bool = True
    disclaimer: str = "Simulated estimate only; not actual measured hotel savings."


@dataclass(frozen=True)
class DetailedSavingsBreakdown:
    """Room-level, appliance-level, and action-count savings breakdown."""

    comparison: SavingsComparison
    automation_action_count: int
    room_rows: list[dict]
    appliance_rows: list[dict]


@dataclass(frozen=True)
class MonthlySavingsEstimate:
    """Configurable monthly energy and cost savings projection (simulated)."""

    num_rooms: int
    avoided_power_w_per_room: float
    hours_per_day: float
    days_per_month: int
    tariff_inr_per_kwh: float
    daily_energy_avoided_kwh: float
    monthly_energy_avoided_kwh: float
    monthly_cost_avoided_inr: float
    is_simulated: bool = True
    disclaimer: str = "Simulated projection only; not guaranteed actual hotel savings."


def compare_baseline_vs_managed(
    baseline_energy_kwh: float,
    managed_energy_kwh: float,
    tariff: TariffConfig | None = None,
) -> SavingsComparison:
    """Compute energy and cost savings between baseline and managed runs."""
    base = validate_finite_number(baseline_energy_kwh, "baseline_energy_kwh")
    managed = validate_finite_number(managed_energy_kwh, "managed_energy_kwh")
    if base < 0 or managed < 0:
        raise ValueError("Energy values cannot be negative.")

    effective_tariff = tariff or TariffConfig()
    avoided_kwh = round(base - managed, 6)
    base_cost = calculate_electricity_cost(base, effective_tariff)
    managed_cost = calculate_electricity_cost(managed, effective_tariff)
    cost_avoided = round(base_cost - managed_cost, 4)

    pct_reduction = 0.0 if base == 0.0 else round((avoided_kwh / base) * 100.0, 2)

    return SavingsComparison(
        baseline_energy_kwh=round(base, 6),
        managed_energy_kwh=round(managed, 6),
        energy_avoided_kwh=avoided_kwh,
        baseline_cost_inr=base_cost,
        managed_cost_inr=managed_cost,
        cost_avoided_inr=cost_avoided,
        percentage_reduction=pct_reduction,
    )


def compute_detailed_savings_breakdown(
    baseline_result: SimulationResult,
    managed_result: SimulationResult,
    tariff: TariffConfig | None = None,
) -> DetailedSavingsBreakdown:
    """Compute room-level, appliance-level, and action-count savings breakdown."""
    effective_tariff = tariff or TariffConfig()
    comparison = compare_baseline_vs_managed(
        baseline_result.accumulator.get_total_energy_kwh(),
        managed_result.accumulator.get_total_energy_kwh(),
        tariff=effective_tariff,
    )

    action_count = (
        len([e for e in managed_result.controller.events if e.priority != 1])
        if managed_result.controller is not None
        else 0
    )

    room_ids = sorted(
        set(baseline_result.accumulator._room_kwh.keys())
        | set(managed_result.accumulator._room_kwh.keys())
    )
    room_rows = []
    for rid in room_ids:
        b_kwh = baseline_result.accumulator.get_room_energy_kwh(rid)
        m_kwh = managed_result.accumulator.get_room_energy_kwh(rid)
        av_kwh = round(b_kwh - m_kwh, 6)
        room_rows.append(
            {
                "room_id": rid,
                "baseline_kwh": b_kwh,
                "managed_kwh": m_kwh,
                "avoided_kwh": av_kwh,
                "cost_avoided_inr": round(av_kwh * effective_tariff.rate_inr_per_kwh, 4),
            }
        )

    app_keys = sorted(
        set(baseline_result.accumulator._appliance_kwh.keys())
        | set(managed_result.accumulator._appliance_kwh.keys())
    )
    app_rows = []
    for rid, aid in app_keys:
        b_kwh = baseline_result.accumulator.get_appliance_energy_kwh(rid, aid)
        m_kwh = managed_result.accumulator.get_appliance_energy_kwh(rid, aid)
        av_kwh = round(b_kwh - m_kwh, 6)
        app_rows.append(
            {
                "room_id": rid,
                "appliance_id": aid,
                "baseline_kwh": b_kwh,
                "managed_kwh": m_kwh,
                "avoided_kwh": av_kwh,
                "cost_avoided_inr": round(av_kwh * effective_tariff.rate_inr_per_kwh, 4),
            }
        )

    return DetailedSavingsBreakdown(
        comparison=comparison,
        automation_action_count=action_count,
        room_rows=room_rows,
        appliance_rows=app_rows,
    )


def run_baseline_vs_managed_simulation(
    hotel_factory: Callable[[], Hotel],
    start_time: datetime,
    num_steps: int,
    interval_seconds: int = 60,
    seed: int = 42,
    tariff: TariffConfig | None = None,
    automation_config: AutomationConfig | None = None,
    fault_injections: list[FaultInjection] | None = None,
    variation_pct: float = 0.0,
) -> tuple[SavingsComparison, SimulationResult, SimulationResult]:
    """Run a fair baseline-vs-managed comparison with identical fault protection."""
    baseline_hotel = hotel_factory()
    managed_hotel = hotel_factory()

    schedule = generate_occupancy_schedule(
        room_ids=list(baseline_hotel.rooms.keys()),
        start_time=start_time,
        num_steps=num_steps,
        interval_seconds=interval_seconds,
        seed=seed,
    )

    base_cfg = automation_config or AutomationConfig()
    baseline_controller = AutomationController(
        config=AutomationConfig(
            recovery_delay_seconds=base_cfg.recovery_delay_seconds,
            min_ac_restart_seconds=base_cfg.min_ac_restart_seconds,
            re_enable_on_occupied=base_cfg.re_enable_on_occupied,
            enable_routine_energy_saving=False,
        )
    )
    managed_controller = AutomationController(
        config=AutomationConfig(
            recovery_delay_seconds=base_cfg.recovery_delay_seconds,
            min_ac_restart_seconds=base_cfg.min_ac_restart_seconds,
            re_enable_on_occupied=base_cfg.re_enable_on_occupied,
            enable_routine_energy_saving=True,
        )
    )

    baseline_result = run_time_series_simulation(
        hotel=baseline_hotel,
        start_time=start_time,
        num_steps=num_steps,
        interval_seconds=interval_seconds,
        occupancy_schedule=schedule,
        fault_injections=fault_injections,
        tariff=tariff,
        enable_automation=True,
        controller=baseline_controller,
        variation_pct=variation_pct,
        seed=seed,
    )

    managed_result = run_time_series_simulation(
        hotel=managed_hotel,
        start_time=start_time,
        num_steps=num_steps,
        interval_seconds=interval_seconds,
        occupancy_schedule=schedule,
        fault_injections=fault_injections,
        tariff=tariff,
        enable_automation=True,
        controller=managed_controller,
        variation_pct=variation_pct,
        seed=seed,
    )

    comparison = compare_baseline_vs_managed(
        baseline_energy_kwh=baseline_result.accumulator.get_total_energy_kwh(),
        managed_energy_kwh=managed_result.accumulator.get_total_energy_kwh(),
        tariff=tariff,
    )
    return comparison, baseline_result, managed_result


def calculate_monthly_savings_estimate(
    num_rooms: int = 100,
    avoided_power_w_per_room: float = 700.0,
    hours_per_day: float = 4.0,
    days_per_month: int = 30,
    tariff_inr_per_kwh: float = 9.0,
) -> MonthlySavingsEstimate:
    """Calculate configurable monthly simulated energy and cost savings."""
    if num_rooms <= 0:
        raise ValueError("num_rooms must be positive.")
    power_w = validate_finite_number(avoided_power_w_per_room, "avoided_power_w_per_room")
    hours = validate_finite_number(hours_per_day, "hours_per_day")
    rate = validate_finite_number(tariff_inr_per_kwh, "tariff_inr_per_kwh")
    if power_w < 0:
        raise ValueError("avoided_power_w_per_room cannot be negative.")
    if not (0.0 <= hours <= 24.0):
        raise ValueError("hours_per_day must be between 0 and 24.")
    if days_per_month <= 0 or days_per_month > 31:
        raise ValueError("days_per_month must be between 1 and 31.")
    if rate < 0:
        raise ValueError("tariff_inr_per_kwh cannot be negative.")

    daily_kwh = round((num_rooms * power_w * hours) / 1000.0, 4)
    monthly_kwh = round(daily_kwh * days_per_month, 4)
    monthly_cost = round(monthly_kwh * rate, 4)

    return MonthlySavingsEstimate(
        num_rooms=num_rooms,
        avoided_power_w_per_room=power_w,
        hours_per_day=hours,
        days_per_month=days_per_month,
        tariff_inr_per_kwh=rate,
        daily_energy_avoided_kwh=daily_kwh,
        monthly_energy_avoided_kwh=monthly_kwh,
        monthly_cost_avoided_inr=monthly_cost,
    )
