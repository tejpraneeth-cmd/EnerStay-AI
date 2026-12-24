"""Time-series virtual electrical simulation engine.

Note: This module implements a simplified electrical model (steady-state RMS AC
and DC relationships) for educational and prototyping purposes. It is not a
detailed physical or transient electro-mechanical appliance model.
"""

import random
from dataclasses import dataclass
from datetime import datetime, timedelta

from .appliances import VirtualAppliance
from .automation import AutomationController
from .electrical import (
    calculate_ac_apparent_power,
    calculate_ac_real_power,
    calculate_dc_power,
    detect_anomalies,
    is_excessive_power,
)
from .energy import EnergyAccumulator
from .hotel import Hotel
from .models import AnomalyType, ElectricalReading, ScenarioType, SupplyType
from .tariff import TariffConfig, calculate_electricity_cost


@dataclass(frozen=True)
class FaultInjection:
    """Deterministic fault or excessive-load injection for a simulation step range."""

    room_id: str
    appliance_id: str
    start_step: int
    end_step: int
    voltage_multiplier: float = 1.0
    current_multiplier: float = 1.0


@dataclass(frozen=True)
class TimeSeriesRecord:
    """Single timestamped simulation record for one appliance."""

    timestamp: datetime
    room_id: str
    room_type: str
    appliance_id: str
    appliance_type: str
    supply_type: str
    occupancy_state: bool
    appliance_state: bool
    voltage_v: float
    current_a: float
    power_factor: float | None
    real_power_w: float
    interval_energy_kwh: float
    cumulative_energy_kwh: float
    estimated_cost_inr: float
    electrical_anomaly_status: str
    automation_status: str
    source: str = "simulated_virtual_sensor"
    is_simulated: bool = True
    requested_state: bool = True
    apparent_power_va: float | None = None
    pre_protection_voltage_v: float = 0.0
    pre_protection_current_a: float = 0.0
    pre_protection_power_w: float = 0.0


@dataclass
class SimulationResult:
    """Aggregated output of a time-series hotel simulation."""

    records: list[TimeSeriesRecord]
    accumulator: EnergyAccumulator
    controller: AutomationController | None


def build_appliance_reading(
    appliance: VirtualAppliance,
    timestamp: datetime,
    voltage_multiplier: float = 1.0,
    current_multiplier: float = 1.0,
) -> ElectricalReading:
    """Build a simulated ElectricalReading for an appliance at a timestamp."""
    cfg = appliance.config
    voltage = round(cfg.rated_voltage_v * voltage_multiplier, 4)
    current = (
        round(cfg.rated_current_a * current_multiplier, 4)
        if appliance.is_enabled
        else 0.0
    )

    if cfg.supply_type == SupplyType.DC:
        real_power = calculate_dc_power(voltage, current)
        apparent_power = None
        pf = None
    else:
        real_power = calculate_ac_real_power(voltage, current, cfg.power_factor)
        apparent_power = calculate_ac_apparent_power(voltage, current)
        pf = cfg.power_factor

    anomalies = detect_anomalies(voltage, current, cfg)
    if is_excessive_power(real_power, cfg):
        if anomalies == (AnomalyType.NORMAL,):
            anomalies = (AnomalyType.EXCESSIVE_POWER,)
        else:
            anomalies = anomalies + (AnomalyType.EXCESSIVE_POWER,)

    return ElectricalReading(
        appliance_id=cfg.appliance_id,
        appliance_name=cfg.name,
        supply_type=cfg.supply_type,
        voltage_v=voltage,
        current_a=current,
        power_factor=pf,
        real_power_w=real_power,
        apparent_power_va=apparent_power,
        scenario=ScenarioType.NORMAL,
        anomalies=anomalies,
        timestamp=timestamp,
        is_simulated=True,
        source="simulated_virtual_sensor",
    )


def evaluate_and_record_appliance(
    timestamp: datetime,
    room,
    appliance: VirtualAppliance,
    v_mult: float,
    i_mult: float,
    accumulator: EnergyAccumulator,
    tariff: TariffConfig,
    controller: AutomationController | None,
) -> TimeSeriesRecord:
    """Evaluate one appliance step, preserving pre- and post-protection readings."""
    aid = appliance.config.appliance_id
    requested_state = appliance.is_enabled

    # Pre-protection reading (captures the fault-triggering V, I, P if appliance was ON)
    pre_reading = build_appliance_reading(appliance, timestamp, v_mult, i_mult)

    if controller is not None:
        automation_status = controller.evaluate_appliance(
            timestamp, room, appliance, pre_reading
        )
    else:
        automation_status = "UNMANAGED_BASELINE"

    # If protection shut off an active appliance, capture the post-protection reading
    if requested_state and not appliance.is_enabled and "PROTECTION_SHUTOFF" in automation_status:
        effective_voltage = pre_reading.voltage_v
        effective_current = 0.0
        effective_power = 0.0
        effective_apparent = 0.0 if pre_reading.supply_type == SupplyType.AC else None
    else:
        effective_voltage = pre_reading.voltage_v
        effective_current = pre_reading.current_a
        effective_power = pre_reading.real_power_w
        effective_apparent = pre_reading.apparent_power_va

    interval_kwh = accumulator.record_power(
        room.room_id, aid, timestamp, effective_power
    )
    cum_kwh = accumulator.get_appliance_energy_kwh(room.room_id, aid)
    cum_cost = calculate_electricity_cost(cum_kwh, tariff)
    anomaly_status = ",".join(a.value for a in pre_reading.anomalies)

    return TimeSeriesRecord(
        timestamp=timestamp,
        room_id=room.room_id,
        room_type=room.room_type.value,
        appliance_id=aid,
        appliance_type=appliance.config.appliance_type.value,
        supply_type=appliance.config.supply_type.value,
        occupancy_state=room.occupancy_sensor.is_occupied,
        appliance_state=appliance.is_enabled,
        voltage_v=effective_voltage,
        current_a=effective_current,
        power_factor=pre_reading.power_factor,
        real_power_w=effective_power,
        interval_energy_kwh=interval_kwh,
        cumulative_energy_kwh=cum_kwh,
        estimated_cost_inr=cum_cost,
        electrical_anomaly_status=anomaly_status,
        automation_status=automation_status,
        source=pre_reading.source,
        is_simulated=True,
        requested_state=requested_state,
        apparent_power_va=effective_apparent,
        pre_protection_voltage_v=pre_reading.voltage_v,
        pre_protection_current_a=pre_reading.current_a,
        pre_protection_power_w=pre_reading.real_power_w,
    )


def run_time_series_simulation(
    hotel: Hotel,
    start_time: datetime,
    num_steps: int,
    interval_seconds: int = 60,
    occupancy_schedule: dict[str, list[tuple[datetime, bool]]] | None = None,
    fault_injections: list[FaultInjection] | None = None,
    tariff: TariffConfig | None = None,
    enable_automation: bool = True,
    controller: AutomationController | None = None,
    variation_pct: float = 0.0,
    seed: int = 42,
) -> SimulationResult:
    """Run a deterministic/seeded time-series simulation across all hotel rooms."""
    if num_steps <= 0:
        raise ValueError("num_steps must be positive.")
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be positive.")
    if not (0.0 <= variation_pct <= 0.05):
        raise ValueError("variation_pct must be between 0.0 and 0.05 for normal variation.")

    rng = random.Random(seed)
    effective_tariff = tariff or TariffConfig()
    accumulator = EnergyAccumulator(tariff=effective_tariff)
    active_controller = (
        (controller or AutomationController()) if enable_automation else None
    )
    injections = fault_injections or []
    records: list[TimeSeriesRecord] = []

    for step in range(num_steps):
        ts = start_time + timedelta(seconds=step * interval_seconds)

        for room in hotel.rooms.values():
            if occupancy_schedule and room.room_id in occupancy_schedule:
                _, occupied = occupancy_schedule[room.room_id][step]
                room.occupancy_sensor.set_occupied(
                    occupied, ts, reason="simulated_schedule"
                )

            for appliance in room.appliances:
                aid = appliance.config.appliance_id

                v_mult = 1.0 + (
                    rng.uniform(-variation_pct, variation_pct) if variation_pct > 0 else 0.0
                )
                i_mult = 1.0 + (
                    rng.uniform(-variation_pct, variation_pct) if variation_pct > 0 else 0.0
                )

                for inj in injections:
                    if (
                        inj.room_id == room.room_id
                        and inj.appliance_id == aid
                        and inj.start_step <= step <= inj.end_step
                    ):
                        v_mult = inj.voltage_multiplier
                        i_mult = inj.current_multiplier

                records.append(
                    evaluate_and_record_appliance(
                        timestamp=ts,
                        room=room,
                        appliance=appliance,
                        v_mult=v_mult,
                        i_mult=i_mult,
                        accumulator=accumulator,
                        tariff=effective_tariff,
                        controller=active_controller,
                    )
                )

    return SimulationResult(
        records=records,
        accumulator=accumulator,
        controller=active_controller,
    )
