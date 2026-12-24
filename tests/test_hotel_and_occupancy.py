"""Automated tests for multi-room hotel model, scaling, and virtual occupancy."""

from datetime import datetime, timedelta
import pytest

from smart_hotel_energy import (
    Hotel,
    Room,
    RoomType,
    VirtualOccupancySensor,
    create_ac_appliance,
    create_default_hotel,
    create_scalable_hotel,
)


def test_default_hotel_rooms_and_unique_appliance_ids() -> None:
    hotel = create_default_hotel()
    assert hotel.room_count == 5
    assert list(hotel.rooms.keys()) == [
        "room_101",
        "room_102",
        "room_103",
        "conf_1",
        "reception",
    ]
    all_appliance_ids = [
        a.config.appliance_id
        for room in hotel.rooms.values()
        for a in room.appliances
    ]
    assert len(all_appliance_ids) == 15
    assert len(set(all_appliance_ids)) == 15


def test_duplicate_appliance_ids_rejected() -> None:
    dup_a = create_ac_appliance(appliance_id="dup_id")
    dup_b = create_ac_appliance(appliance_id="dup_id")
    with pytest.raises(ValueError, match="Duplicate appliance_id"):
        Room(
            room_id="room_x",
            name="Room X",
            room_type=RoomType.GUEST_ROOM,
            appliances=[dup_a, dup_b],
            occupancy_sensor=VirtualOccupancySensor("room_x"),
        )

    r1 = Room(
        room_id="r1",
        name="R1",
        room_type=RoomType.GUEST_ROOM,
        appliances=[create_ac_appliance(appliance_id="shared_id")],
        occupancy_sensor=VirtualOccupancySensor("r1"),
    )
    r2 = Room(
        room_id="r2",
        name="R2",
        room_type=RoomType.GUEST_ROOM,
        appliances=[create_ac_appliance(appliance_id="shared_id")],
        occupancy_sensor=VirtualOccupancySensor("r2"),
    )
    with pytest.raises(ValueError, match="Duplicate appliance_id"):
        Hotel(name="Bad Hotel", rooms={"r1": r1, "r2": r2})


def test_hotel_scaling_to_100_rooms() -> None:
    hotel = create_scalable_hotel(num_guest_rooms=100, include_conference=True, include_reception=True)
    assert hotel.room_count == 102
    all_appliance_ids = [
        a.config.appliance_id
        for room in hotel.rooms.values()
        for a in room.appliances
    ]
    assert len(all_appliance_ids) == 306
    assert len(set(all_appliance_ids)) == 306


def test_occupancy_state_changes_and_vacancy_delay() -> None:
    t0 = datetime(2026, 1, 1, 10, 0, 0)
    sensor = VirtualOccupancySensor(
        room_id="room_101",
        initial_occupied=True,
        vacancy_delay_seconds=300,
        initial_timestamp=t0,
    )
    assert sensor.is_vacant_beyond_delay(t0) is False

    # Room becomes unoccupied at t0 + 60s
    t1 = t0 + timedelta(seconds=60)
    evt = sensor.set_occupied(False, t1, reason="guest_left")
    assert evt is not None
    assert evt.previous_state is True
    assert evt.new_state is False
    assert evt.is_simulated is True

    # At +299s from t1 (total 359s), delay of 300s is not yet reached
    assert sensor.is_vacant_beyond_delay(t1 + timedelta(seconds=299)) is False
    # At +300s from t1, vacancy delay is reached
    assert sensor.is_vacant_beyond_delay(t1 + timedelta(seconds=300)) is True

    # Guest returns
    t2 = t1 + timedelta(seconds=360)
    sensor.set_occupied(True, t2, reason="guest_returned")
    assert sensor.is_vacant_beyond_delay(t2) is False
    assert len(sensor.events) == 2
