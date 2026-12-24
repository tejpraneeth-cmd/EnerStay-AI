"""Automated tests for virtual appliances and deterministic scenario simulation."""

import pytest

from smart_hotel_energy import (
    AnomalyType,
    ApplianceType,
    ElectricalReading,
    ScenarioType,
    SupplyType,
    create_ac_appliance,
    create_default_room_appliances,
    create_fan_appliance,
    create_lighting_appliance,
    simulate_reading,
    simulate_room_readings,
)


def test_default_room_appliances() -> None:
    appliances = create_default_room_appliances()
    assert len(appliances) == 3
    types = [a.config.appliance_type for a in appliances]
    assert types == [ApplianceType.AC, ApplianceType.FAN, ApplianceType.LIGHTING]


def test_configurable_ac_and_dc_appliances() -> None:
    dc_fan = create_fan_appliance(
        appliance_id="fan_dc",
        supply_type=SupplyType.DC,
        rated_voltage_v=24.0,
        rated_current_a=1.5,
    )
    assert dc_fan.config.supply_type == SupplyType.DC
    assert dc_fan.config.power_factor == 1.0

    ac_light = create_lighting_appliance(
        appliance_id="light_ac",
        supply_type=SupplyType.AC,
        rated_voltage_v=230.0,
        rated_current_a=0.1,
        power_factor=0.95,
    )
    assert ac_light.config.supply_type == SupplyType.AC
    assert ac_light.config.power_factor == 0.95


@pytest.mark.parametrize(
    ("scenario", "expected_anomaly"),
    [
        (ScenarioType.NORMAL, AnomalyType.NORMAL),
        (ScenarioType.OVERVOLTAGE, AnomalyType.OVERVOLTAGE),
        (ScenarioType.UNDERVOLTAGE, AnomalyType.UNDERVOLTAGE),
        (ScenarioType.OVERCURRENT, AnomalyType.OVERCURRENT),
    ],
)
def test_deterministic_scenarios_ac_appliance(
    scenario: ScenarioType,
    expected_anomaly: AnomalyType,
) -> None:
    ac = create_ac_appliance()
    reading_1 = simulate_reading(ac, scenario=scenario)
    reading_2 = simulate_reading(ac, scenario=scenario)

    assert reading_1 == reading_2
    assert reading_1.is_simulated is True
    assert reading_1.source == "simulated_virtual_sensor"
    assert reading_1.supply_type == SupplyType.AC
    assert reading_1.anomalies == (expected_anomaly,)
    assert reading_1.power_factor == 0.85
    assert reading_1.apparent_power_va is not None


@pytest.mark.parametrize(
    ("scenario", "expected_anomaly"),
    [
        (ScenarioType.NORMAL, AnomalyType.NORMAL),
        (ScenarioType.OVERVOLTAGE, AnomalyType.OVERVOLTAGE),
        (ScenarioType.UNDERVOLTAGE, AnomalyType.UNDERVOLTAGE),
        (ScenarioType.OVERCURRENT, AnomalyType.OVERCURRENT),
    ],
)
def test_deterministic_scenarios_dc_appliance(
    scenario: ScenarioType,
    expected_anomaly: AnomalyType,
) -> None:
    light = create_lighting_appliance(supply_type=SupplyType.DC)
    reading = simulate_reading(light, scenario=scenario)

    assert reading.is_simulated is True
    assert reading.supply_type == SupplyType.DC
    assert reading.power_factor is None
    assert reading.apparent_power_va is None
    assert reading.anomalies == (expected_anomaly,)
    assert reading.real_power_w == round(reading.voltage_v * reading.current_a, 4)


def test_disabled_appliance_draws_zero_current_and_power() -> None:
    ac = create_ac_appliance(is_enabled=False)
    reading = simulate_reading(ac, scenario=ScenarioType.NORMAL)
    assert reading.voltage_v == 230.0
    assert reading.current_a == 0.0
    assert reading.real_power_w == 0.0
    assert reading.apparent_power_va == 0.0
    assert reading.anomalies == (AnomalyType.NORMAL,)


def test_simulate_room_readings() -> None:
    appliances = create_default_room_appliances()
    readings = simulate_room_readings(appliances, scenario=ScenarioType.NORMAL)
    assert len(readings) == 3
    assert all(r.is_simulated for r in readings)
    assert all(r.anomalies == (AnomalyType.NORMAL,) for r in readings)


def test_cannot_mark_reading_as_non_simulated() -> None:
    with pytest.raises(ValueError, match="is_simulated"):
        ElectricalReading(
            appliance_id="ac_1",
            appliance_name="AC",
            supply_type=SupplyType.AC,
            voltage_v=230.0,
            current_a=6.5,
            power_factor=0.85,
            real_power_w=1270.75,
            apparent_power_va=1495.0,
            scenario=ScenarioType.NORMAL,
            anomalies=(AnomalyType.NORMAL,),
            is_simulated=False,
        )
