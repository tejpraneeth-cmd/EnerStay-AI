"""Configurable multi-room hotel model."""

from dataclasses import dataclass, field
from enum import Enum

from .appliances import (
    VirtualAppliance,
    create_ac_appliance,
    create_fan_appliance,
    create_lighting_appliance,
)
from .occupancy import VirtualOccupancySensor


class RoomType(str, Enum):
    """Supported hotel room categories."""

    GUEST_ROOM = "GUEST_ROOM"
    CONFERENCE_ROOM = "CONFERENCE_ROOM"
    RECEPTION = "RECEPTION"


@dataclass
class Room:
    """Represents a hotel room with occupancy sensor and configurable appliances."""

    room_id: str
    name: str
    room_type: RoomType
    appliances: list[VirtualAppliance]
    occupancy_sensor: VirtualOccupancySensor
    manual_override: bool = False

    def __post_init__(self) -> None:
        if not self.room_id.strip():
            raise ValueError("room_id must be a non-empty string.")
        if not self.name.strip():
            raise ValueError("name must be a non-empty string.")

        seen_ids: set[str] = set()
        for appliance in self.appliances:
            aid = appliance.config.appliance_id
            if aid in seen_ids:
                raise ValueError(
                    f"Duplicate appliance_id '{aid}' in room '{self.room_id}'."
                )
            seen_ids.add(aid)

    def get_appliance(self, appliance_id: str) -> VirtualAppliance:
        """Retrieve an appliance by its unique ID within the room."""
        for appliance in self.appliances:
            if appliance.config.appliance_id == appliance_id:
                return appliance
        raise KeyError(f"Appliance '{appliance_id}' not found in room '{self.room_id}'.")


@dataclass
class Hotel:
    """Represents a configurable multi-room hotel."""

    name: str
    rooms: dict[str, Room] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Hotel name must be a non-empty string.")

        seen_appliance_ids: set[str] = set()
        for room_id, room in self.rooms.items():
            if room_id != room.room_id:
                raise ValueError(
                    f"Room key '{room_id}' does not match room.room_id '{room.room_id}'."
                )
            for appliance in room.appliances:
                aid = appliance.config.appliance_id
                if aid in seen_appliance_ids:
                    raise ValueError(
                        f"Duplicate appliance_id '{aid}' across hotel rooms."
                    )
                seen_appliance_ids.add(aid)

    def add_room(self, room: Room) -> None:
        """Add a room to the hotel after validating unique room and appliance IDs."""
        if room.room_id in self.rooms:
            raise ValueError(f"Duplicate room_id '{room.room_id}' in hotel.")
        existing_appliance_ids = {
            a.config.appliance_id
            for existing in self.rooms.values()
            for a in existing.appliances
        }
        for appliance in room.appliances:
            if appliance.config.appliance_id in existing_appliance_ids:
                raise ValueError(
                    f"Duplicate appliance_id '{appliance.config.appliance_id}' across hotel rooms."
                )
        self.rooms[room.room_id] = room

    @property
    def room_count(self) -> int:
        return len(self.rooms)


def _build_room_appliances(
    room_id: str,
    is_reception: bool = False,
) -> list[VirtualAppliance]:
    """Create standard AC, Fan, and Lighting appliances with globally unique IDs."""
    return [
        create_ac_appliance(
            appliance_id=f"{room_id}_ac_1",
            name=f"{room_id} Split AC",
            is_essential=False,
        ),
        create_fan_appliance(
            appliance_id=f"{room_id}_fan_1",
            name=f"{room_id} Ceiling Fan",
            is_essential=False,
        ),
        create_lighting_appliance(
            appliance_id=f"{room_id}_light_1",
            name=f"{room_id} LED Lighting",
            is_essential=True if is_reception else True,
        ),
    ]


def create_default_hotel(
    name: str = "Smart Eco Hotel",
    vacancy_delay_seconds: int = 300,
) -> Hotel:
    """Create the initial 5-room hotel configuration."""
    specs = [
        ("room_101", "Guest Room 101", RoomType.GUEST_ROOM, True, False),
        ("room_102", "Guest Room 102", RoomType.GUEST_ROOM, False, False),
        ("room_103", "Guest Room 103", RoomType.GUEST_ROOM, True, False),
        ("conf_1", "Conference Room", RoomType.CONFERENCE_ROOM, False, False),
        ("reception", "Reception", RoomType.RECEPTION, True, True),
    ]
    rooms: dict[str, Room] = {}
    for room_id, room_name, room_type, occupied, is_reception in specs:
        rooms[room_id] = Room(
            room_id=room_id,
            name=room_name,
            room_type=room_type,
            appliances=_build_room_appliances(room_id, is_reception=is_reception),
            occupancy_sensor=VirtualOccupancySensor(
                room_id=room_id,
                initial_occupied=occupied,
                vacancy_delay_seconds=vacancy_delay_seconds,
            ),
        )
    return Hotel(name=name, rooms=rooms)


def create_scalable_hotel(
    num_guest_rooms: int = 100,
    include_conference: bool = False,
    include_reception: bool = False,
    vacancy_delay_seconds: int = 300,
    name: str = "Scalable Smart Hotel",
) -> Hotel:
    """Programmatically create a hotel with N guest rooms (scales to 100+ rooms)."""
    if num_guest_rooms <= 0:
        raise ValueError("num_guest_rooms must be positive.")

    hotel = Hotel(name=name)
    for idx in range(1, num_guest_rooms + 1):
        room_id = f"room_{idx:03d}"
        hotel.add_room(
            Room(
                room_id=room_id,
                name=f"Guest Room {idx:03d}",
                room_type=RoomType.GUEST_ROOM,
                appliances=_build_room_appliances(room_id, is_reception=False),
                occupancy_sensor=VirtualOccupancySensor(
                    room_id=room_id,
                    initial_occupied=(idx % 2 == 1),
                    vacancy_delay_seconds=vacancy_delay_seconds,
                ),
            )
        )

    if include_conference:
        hotel.add_room(
            Room(
                room_id="conf_1",
                name="Conference Room",
                room_type=RoomType.CONFERENCE_ROOM,
                appliances=_build_room_appliances("conf_1", is_reception=False),
                occupancy_sensor=VirtualOccupancySensor(
                    room_id="conf_1",
                    initial_occupied=False,
                    vacancy_delay_seconds=vacancy_delay_seconds,
                ),
            )
        )

    if include_reception:
        hotel.add_room(
            Room(
                room_id="reception",
                name="Reception",
                room_type=RoomType.RECEPTION,
                appliances=_build_room_appliances("reception", is_reception=True),
                occupancy_sensor=VirtualOccupancySensor(
                    room_id="reception",
                    initial_occupied=True,
                    vacancy_delay_seconds=vacancy_delay_seconds,
                ),
            )
        )

    return hotel
