"""Automated tests for energy accumulation, cost, automation rules, and alerts."""

from datetime import datetime, timedelta
import pytest

from smart_hotel_energy import (
    AnomalyType,
    AutomationConfig,
    AutomationController,
    EnergyAccumulator,
    FaultInjection,
    TariffConfig,
    calculate_electricity_cost,
    create_default_hotel,
    run_time_series_simulation,
    simulate_reading,
    ScenarioType,
)


def test_energy_accumulation_and_duplicate_or_out_of_order_timestamps() -> None:
    acc = EnergyAccumulator(tariff=TariffConfig(rate_inr_per_kwh=9.0))
    t0 = datetime(2026, 1, 1, 8, 0, 0)
    t1 = t0 + timedelta(hours=1)

    # First reading initializes clock -> 0.0 kWh
    assert acc.record_power("room_101", "ac_1", t0, 1000.0) == 0.0
    # 1 hour at 1000 W = 1.0 kWh
    assert acc.record_power("room_101", "ac_1", t1, 1000.0) == 1.0
    # Duplicate timestamp must not double-count
    assert acc.record_power("room_101", "ac_1", t1, 1000.0) == 0.0
    assert acc.get_appliance_energy_kwh("room_101", "ac_1") == 1.0
    assert acc.get_room_energy_kwh("room_101") == 1.0
    assert acc.get_total_energy_kwh() == 1.0
    assert acc.get_total_cost_inr() == 9.0

    # Out-of-order timestamp must raise ValueError
    with pytest.raises(ValueError, match="Out-of-order"):
        acc.record_power("room_101", "ac_1", t0, 1000.0)


def test_electricity_cost_calculation() -> None:
    tariff = TariffConfig(rate_inr_per_kwh=9.0)
    assert calculate_electricity_cost(10.0, tariff) == 90.0
    assert calculate_electricity_cost(0.0, tariff) == 0.0


def test_unoccupied_automation_and_essential_protection() -> None:
    hotel = create_default_hotel(vacancy_delay_seconds=60)
    room = hotel.rooms["room_102"]  # starts unoccupied
    t0 = datetime(2026, 1, 1, 9, 0, 0)
    room.occupancy_sensor.set_occupied(True, t0)
    t1 = t0 + timedelta(seconds=10)
    room.occupancy_sensor.set_occupied(False, t1)

    controller = AutomationController()
    t2 = t1 + timedelta(seconds=60)

    ac = room.get_appliance("room_102_ac_1")
    light = room.get_appliance("room_102_light_1")  # essential=True

    ac_status = controller.evaluate_appliance(t2, room, ac, simulate_reading(ac, ScenarioType.NORMAL))
    light_status = controller.evaluate_appliance(
        t2, room, light, simulate_reading(light, ScenarioType.NORMAL)
    )

    assert ac_status == "AUTO_OFF_UNOCCUPIED"
    assert ac.is_enabled is False
    assert light_status == "ESSENTIAL_PROTECTED"
    assert light.is_enabled is True


def test_occupied_room_guest_comfort_and_excessive_power_alert() -> None:
    hotel = create_default_hotel()
    room = hotel.rooms["room_101"]  # occupied
    ac = room.get_appliance("room_101_ac_1")
    t0 = datetime(2026, 1, 1, 9, 0, 0)

    # Inject high current that triggers excessive power (> 1524.9 W) without exceeding overcurrent (8.125 A)
    # 230 V * 7.8 A * 0.85 = 1524.9 W -> use 8.0 A -> 1564.0 W
    result = run_time_series_simulation(
        hotel=hotel,
        start_time=t0,
        num_steps=2,
        interval_seconds=60,
        fault_injections=[
            FaultInjection(
                room_id="room_101",
                appliance_id="room_101_ac_1",
                start_step=0,
                end_step=1,
                voltage_multiplier=1.0,
                current_multiplier=8.0 / 6.5,
            )
        ],
        enable_automation=True,
    )
    ac_records = [r for r in result.records if r.appliance_id == "room_101_ac_1"]
    assert ac_records[0].automation_status == "EXCESSIVE_POWER_ALERT"
    assert ac.is_enabled is True  # Occupied AC must NOT be turned off solely for high consumption


def test_manual_override_and_electrical_fault_priority_and_alert_dedup() -> None:
    hotel = create_default_hotel(vacancy_delay_seconds=60)
    room = hotel.rooms["room_102"]
    room.manual_override = True
    t0 = datetime(2026, 1, 1, 9, 0, 0)
    room.occupancy_sensor.set_occupied(True, t0)
    t1 = t0 + timedelta(seconds=10)
    room.occupancy_sensor.set_occupied(False, t1)
    t2 = t1 + timedelta(seconds=120)

    controller = AutomationController(AutomationConfig(recovery_delay_seconds=60, min_ac_restart_seconds=60))
    ac = room.get_appliance("room_102_ac_1")

    # Manual override prevents routine unoccupied shutoff
    status_normal = controller.evaluate_appliance(
        t2, room, ac, simulate_reading(ac, ScenarioType.NORMAL)
    )
    assert status_normal == "MANUAL_OVERRIDE"
    assert ac.is_enabled is True

    # Electrical fault overrides manual override and triggers protection shutoff
    ov_reading = simulate_reading(ac, ScenarioType.OVERVOLTAGE)
    status_fault_1 = controller.evaluate_appliance(t2 + timedelta(seconds=10), room, ac, ov_reading)
    status_fault_2 = controller.evaluate_appliance(t2 + timedelta(seconds=20), room, ac, ov_reading)

    assert "PROTECTION_SHUTOFF" in status_fault_1
    assert ac.is_enabled is False
    # Alert deduplication: only 1 alert emitted for consecutive identical unresolved fault
    ov_alerts = [
        a for a in controller.alert_manager.alerts
        if a.appliance_id == "room_102_ac_1" and a.alert_type == AnomalyType.OVERVOLTAGE
    ]
    assert len(ov_alerts) == 1
    assert "PROTECTION_SHUTOFF" in status_fault_2


def test_combined_electrical_anomalies() -> None:
    hotel = create_default_hotel()
    t0 = datetime(2026, 1, 1, 9, 0, 0)
    result = run_time_series_simulation(
        hotel=hotel,
        start_time=t0,
        num_steps=1,
        interval_seconds=60,
        fault_injections=[
            FaultInjection(
                room_id="room_101",
                appliance_id="room_101_ac_1",
                start_step=0,
                end_step=0,
                voltage_multiplier=1.20,
                current_multiplier=1.40,
            )
        ],
    )
    ac_rec = next(r for r in result.records if r.appliance_id == "room_101_ac_1")
    assert "OVERVOLTAGE" in ac_rec.electrical_anomaly_status
    assert "OVERCURRENT" in ac_rec.electrical_anomaly_status
    assert "EXCESSIVE_POWER" in ac_rec.electrical_anomaly_status
