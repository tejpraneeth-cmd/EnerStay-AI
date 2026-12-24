"""Deterministic virtual sensor simulator for AC and DC hotel appliances."""

from .appliances import VirtualAppliance
from .electrical import (
    calculate_ac_apparent_power,
    calculate_ac_real_power,
    calculate_dc_power,
    detect_anomalies,
)
from .models import ElectricalReading, ScenarioType, SupplyType

# Deterministic multipliers (voltage_factor, current_factor) for test scenarios.
SCENARIO_FACTORS: dict[ScenarioType, tuple[float, float]] = {
    ScenarioType.NORMAL: (1.00, 1.00),
    ScenarioType.OVERVOLTAGE: (1.18, 1.00),
    ScenarioType.UNDERVOLTAGE: (0.80, 1.00),
    ScenarioType.OVERCURRENT: (1.00, 1.40),
}


def simulate_reading(
    appliance: VirtualAppliance,
    scenario: ScenarioType = ScenarioType.NORMAL,
) -> ElectricalReading:
    """Generate a deterministic simulated electrical reading for a virtual appliance."""
    voltage_factor, current_factor = SCENARIO_FACTORS[scenario]
    cfg = appliance.config

    simulated_voltage = round(cfg.rated_voltage_v * voltage_factor, 4)
    simulated_current = (
        round(cfg.rated_current_a * current_factor, 4) if appliance.is_enabled else 0.0
    )

    if cfg.supply_type == SupplyType.DC:
        real_power = calculate_dc_power(simulated_voltage, simulated_current)
        apparent_power = None
        pf = None
    else:
        real_power = calculate_ac_real_power(
            simulated_voltage, simulated_current, cfg.power_factor
        )
        apparent_power = calculate_ac_apparent_power(
            simulated_voltage, simulated_current
        )
        pf = cfg.power_factor

    anomalies = detect_anomalies(simulated_voltage, simulated_current, cfg)

    return ElectricalReading(
        appliance_id=cfg.appliance_id,
        appliance_name=cfg.name,
        supply_type=cfg.supply_type,
        voltage_v=simulated_voltage,
        current_a=simulated_current,
        power_factor=pf,
        real_power_w=real_power,
        apparent_power_va=apparent_power,
        scenario=scenario,
        anomalies=anomalies,
        is_simulated=True,
        source="simulated_virtual_sensor",
    )


def simulate_room_readings(
    appliances: list[VirtualAppliance],
    scenario: ScenarioType = ScenarioType.NORMAL,
) -> list[ElectricalReading]:
    """Generate deterministic simulated readings for all appliances in a room."""
    return [simulate_reading(appliance, scenario=scenario) for appliance in appliances]
