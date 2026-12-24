"""Phase 8 comprehensive scenario validation tests (Checkpoint C)."""

from datetime import datetime, timedelta
import math

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from smart_hotel_energy.api.main import app
from smart_hotel_energy.appliances import create_ac_appliance, create_lighting_appliance
from smart_hotel_energy.automation import AutomationConfig, AutomationController
from smart_hotel_energy.electrical import calculate_ac_real_power, calculate_dc_power
from smart_hotel_energy.energy import EnergyAccumulator
from smart_hotel_energy.hotel import Room, RoomType
from smart_hotel_energy.ml.predictor import JoblibEnergyPredictor
from smart_hotel_energy.models import AnomalyType, ScenarioType
from smart_hotel_energy.occupancy import (
    DoorStatus,
    OperationalMode,
    PhysicalOccupancyStatus,
    PresenceSensorStatus,
    RfidCardStatus,
    StayStatus,
    VirtualOccupancySensor,
)
from smart_hotel_energy.runtime import RuntimeConfig, SimulationRuntime
from smart_hotel_energy.savings import compare_baseline_vs_managed
from smart_hotel_energy.tariff import TariffConfig
from smart_hotel_energy.timeseries import evaluate_and_record_appliance


def _make_guest_room(room_id: str = "R101", initial_occupied: bool = False, delay: int = 300) -> Room:
    t0 = datetime(2026, 1, 1, 10, 0, 0)
    return Room(
        room_id=room_id,
        name=f"Guest Room {room_id}",
        room_type=RoomType.GUEST_ROOM,
        appliances=[
            create_ac_appliance(f"{room_id}_AC"),
            create_lighting_appliance(f"{room_id}_LED", is_essential=True),
        ],
        occupancy_sensor=VirtualOccupancySensor(
            room_id=room_id,
            initial_occupied=initial_occupied,
            vacancy_delay_seconds=delay,
            initial_timestamp=t0,
        ),
    )


def test_checkin_without_entering_and_normal_arrival_return() -> None:
    t0 = datetime(2026, 1, 1, 10, 0, 0)
    room = _make_guest_room(initial_occupied=False, delay=300)
    # Check-in alone must NOT prove physical occupancy
    room.occupancy_sensor.check_in(t0 + timedelta(minutes=1))
    assert room.occupancy_sensor.stay_status == StayStatus.CHECKED_IN
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.VACANT
    assert room.occupancy_sensor.is_occupied is False

    # Normal guest arrival (door opens/closes + presence detected + RFID inserted)
    room.occupancy_sensor.set_presence(PresenceSensorStatus.DETECTED, t0 + timedelta(minutes=2))
    room.occupancy_sensor.set_rfid_card(RfidCardStatus.INSERTED, t0 + timedelta(minutes=2))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.OCCUPIED
    assert room.occupancy_sensor.is_occupied is True

    # Temporary departure + return before vacancy delay (300 s)
    room.occupancy_sensor.set_rfid_card(RfidCardStatus.REMOVED, t0 + timedelta(minutes=5))
    room.occupancy_sensor.set_presence(PresenceSensorStatus.CLEAR, t0 + timedelta(minutes=5))
    assert room.occupancy_sensor.is_vacant_beyond_delay(t0 + timedelta(minutes=7)) is False
    room.occupancy_sensor.set_presence(PresenceSensorStatus.DETECTED, t0 + timedelta(minutes=8))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.OCCUPIED


def test_card_removed_while_occupant_remains_and_spare_card_in_empty_room() -> None:
    t0 = datetime(2026, 1, 1, 10, 0, 0)
    room = _make_guest_room(initial_occupied=True, delay=180)
    controller = AutomationController(AutomationConfig(recovery_delay_seconds=60, min_ac_restart_seconds=60))
    acc = EnergyAccumulator(TariffConfig(rate_inr_per_kwh=9.0))

    # Card removed while second occupant or sleeping guest remains (presence DETECTED)
    room.occupancy_sensor.set_rfid_card(RfidCardStatus.REMOVED, t0 + timedelta(minutes=1))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.OCCUPIED
    rec = evaluate_and_record_appliance(
        t0 + timedelta(minutes=10), room, room.appliances[0], 1.0, 1.0, acc, TariffConfig(9.0), controller
    )
    assert rec.appliance_state is True
    assert rec.automation_status == "NORMAL"

    # Spare card left in empty room (card INSERTED, door CLOSED, presence CLEAR)
    room.occupancy_sensor.set_rfid_card(RfidCardStatus.INSERTED, t0 + timedelta(minutes=11))
    room.occupancy_sensor.set_door(DoorStatus.CLOSED, t0 + timedelta(minutes=11))
    room.occupancy_sensor.set_presence(PresenceSensorStatus.CLEAR, t0 + timedelta(minutes=11))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.VACANT
    assert room.occupancy_sensor.is_vacant_beyond_delay(t0 + timedelta(minutes=15)) is True
    rec2 = evaluate_and_record_appliance(
        t0 + timedelta(minutes=15), room, room.appliances[0], 1.0, 1.0, acc, TariffConfig(9.0), controller
    )
    assert rec2.appliance_state is False
    assert rec2.automation_status == "AUTO_OFF_UNOCCUPIED"


def test_checkout_with_presence_detected_housekeeping_maintenance_and_stale_sensor() -> None:
    t0 = datetime(2026, 1, 1, 10, 0, 0)
    room = _make_guest_room(initial_occupied=True, delay=120)
    controller = AutomationController()
    acc = EnergyAccumulator(TariffConfig(9.0))

    # Check-out while presence still detected -> UNCERTAIN, no disruptive shutoff
    room.occupancy_sensor.check_out(t0 + timedelta(minutes=1))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.UNCERTAIN
    rec = evaluate_and_record_appliance(
        t0 + timedelta(minutes=10), room, room.appliances[0], 1.0, 1.0, acc, TariffConfig(9.0), controller
    )
    assert rec.appliance_state is True
    assert rec.automation_status == "OCCUPANCY_UNCERTAIN_HOLD"

    # Housekeeping mode: staff present while checked out -> OCCUPIED, then vacant -> AUTO_OFF
    room.occupancy_sensor.set_operational_mode(OperationalMode.HOUSEKEEPING, t0 + timedelta(minutes=11))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.OCCUPIED
    room.occupancy_sensor.set_presence(PresenceSensorStatus.CLEAR, t0 + timedelta(minutes=12))
    rec2 = evaluate_and_record_appliance(
        t0 + timedelta(minutes=15), room, room.appliances[0], 1.0, 1.0, acc, TariffConfig(9.0), controller
    )
    assert rec2.appliance_state is False

    # Stale or unavailable sensor -> UNCERTAIN, never confirmed vacant
    room.occupancy_sensor.set_operational_mode(OperationalMode.NORMAL, t0 + timedelta(minutes=16))
    room.occupancy_sensor.set_presence(PresenceSensorStatus.STALE, t0 + timedelta(minutes=16))
    assert room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.UNCERTAIN
    assert room.occupancy_sensor.is_vacant_beyond_delay(t0 + timedelta(minutes=30)) is False


def test_electrical_faults_simultaneous_essential_override_and_ac_restart() -> None:
    t0 = datetime(2026, 1, 1, 10, 0, 0)
    room = _make_guest_room(initial_occupied=True, delay=120)
    room.manual_override = True
    controller = AutomationController(AutomationConfig(recovery_delay_seconds=120, min_ac_restart_seconds=180))
    acc = EnergyAccumulator(TariffConfig(9.0))
    ac = room.appliances[0]
    led_essential = room.appliances[1]

    # Combined fault (OVERVOLTAGE + OVERCURRENT) must trip even essential & manual override
    rec_ac = evaluate_and_record_appliance(
        t0, room, ac, 1.25, 1.35, acc, TariffConfig(9.0), controller
    )
    rec_led = evaluate_and_record_appliance(
        t0, room, led_essential, 1.30, 1.35, acc, TariffConfig(9.0), controller
    )
    assert "PROTECTION_SHUTOFF" in rec_ac.automation_status
    assert "PROTECTION_SHUTOFF" in rec_led.automation_status
    assert ac.is_enabled is False
    assert led_essential.is_enabled is False

    # Fault clears at t0 + 60s, but recovery_delay (120s) and min_ac_restart (180s) block immediate restart
    evaluate_and_record_appliance(
        t0 + timedelta(seconds=60), room, ac, 1.0, 1.0, acc, TariffConfig(9.0), controller
    )
    can_start_early, _ = controller.can_restart(t0 + timedelta(seconds=90), room.room_id, ac)
    assert can_start_early is False
    can_start_later, _ = controller.can_restart(t0 + timedelta(seconds=245), room.room_id, ac)
    assert can_start_later is True


def test_data_integrity_ml_fallback_and_savings_edge_cases() -> None:
    # Invalid numerical inputs rejected
    with pytest.raises(ValueError):
        calculate_dc_power(math.nan, 1.0)
    with pytest.raises(ValueError):
        calculate_ac_real_power(230.0, math.inf, 0.85)

    # Zero baseline & negative savings allowed cleanly without division by zero
    zero_cmp = compare_baseline_vs_managed(0.0, 0.0, TariffConfig(9.0))
    assert zero_cmp.percentage_reduction == 0.0
    neg_cmp = compare_baseline_vs_managed(10.0, 12.0, TariffConfig(9.0))
    assert neg_cmp.energy_avoided_kwh == -2.0

    # Insufficient ML history returns warm-up message instead of crashing
    predictor = JoblibEnergyPredictor()
    pred, is_anom, msg = predictor.predict_latest_from_hotel_history(pd.DataFrame(), 22, 900)
    assert pred is None and is_anom is False and isinstance(msg, str)

    # 100-room simulation runtime reset & step
    rt = SimulationRuntime(RuntimeConfig(use_default_hotel=False, num_guest_rooms=100, sampling_interval_seconds=900))
    assert rt.hotel.room_count == 102
    rt.step_once()
    assert rt.step_count == 1
    rt.reset()
    assert rt.step_count == 0


def test_api_operational_endpoint_and_validation() -> None:
    with TestClient(app) as client:
        client.post("/api/simulation/control", json={"action": "reset"})
        resp = client.post(
            "/api/rooms/room_101/operational",
            json={
                "stay_status": "CHECKED_IN",
                "rfid_card_status": "REMOVED",
                "door_status": "CLOSED",
                "presence_status": "DETECTED",
                "operational_mode": "NORMAL",
            },
        )
        assert resp.status_code == 200
        r101 = next(r for r in resp.json()["rooms"] if r["room_id"] == "room_101")
        assert r101["stay_status"] == "CHECKED_IN"
        assert r101["rfid_card_status"] == "REMOVED"
        assert r101["physical_status"] == "OCCUPIED"

        bad = client.post(
            "/api/rooms/room_101/operational",
            json={"presence_status": "INVALID_SENSOR"},
        )
        assert bad.status_code == 422
