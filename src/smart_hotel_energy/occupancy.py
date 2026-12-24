"""Virtual occupancy sensor simulation for hotel rooms.

Note: All occupancy states and transitions are simulated in software and do not
represent measurements from physical PIR, mmWave, or door sensors.
"""

import random
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum


class StayStatus(str, Enum):
    """Reservation or stay lifecycle status (synthetic room-level only, no PII)."""

    CHECKED_IN = "CHECKED_IN"
    CHECKED_OUT = "CHECKED_OUT"


class PhysicalOccupancyStatus(str, Enum):
    """Confirmed or uncertain physical occupancy state derived from multi-sensor evidence."""

    OCCUPIED = "OCCUPIED"
    VACANT = "VACANT"
    UNCERTAIN = "UNCERTAIN"


class RfidCardStatus(str, Enum):
    """Virtual RFID energy-card holder state (not proof of human presence)."""

    INSERTED = "INSERTED"
    REMOVED = "REMOVED"


class DoorStatus(str, Enum):
    """Simulated magnetic door contact state."""

    CLOSED = "CLOSED"
    OPEN = "OPEN"


class PresenceSensorStatus(str, Enum):
    """Simulated mmWave / PIR presence sensor state."""

    DETECTED = "DETECTED"
    CLEAR = "CLEAR"
    STALE = "STALE"
    UNAVAILABLE = "UNAVAILABLE"


class OperationalMode(str, Enum):
    """Room operational policy mode."""

    NORMAL = "NORMAL"
    HOUSEKEEPING = "HOUSEKEEPING"
    MAINTENANCE = "MAINTENANCE"


@dataclass(frozen=True)
class OccupancyEvent:
    """Recorded simulated occupancy state transition."""

    timestamp: datetime
    room_id: str
    previous_state: bool
    new_state: bool
    reason: str
    is_simulated: bool = True
    source: str = "simulated_occupancy_sensor"


class VirtualOccupancySensor:
    """Simulated occupancy sensor with configurable vacancy delay."""

    def __init__(
        self,
        room_id: str,
        initial_occupied: bool = True,
        vacancy_delay_seconds: int = 300,
        initial_timestamp: datetime | None = None,
    ) -> None:
        if not room_id.strip():
            raise ValueError("room_id must be a non-empty string.")
        if vacancy_delay_seconds < 0:
            raise ValueError("vacancy_delay_seconds cannot be negative.")

        self.room_id = room_id
        self.is_occupied = initial_occupied
        self.vacancy_delay_seconds = vacancy_delay_seconds
        self.last_changed_at = initial_timestamp
        self.unoccupied_since: datetime | None = (
            initial_timestamp if not initial_occupied else None
        )
        self.events: list[OccupancyEvent] = []

        # Granular Phase 8 operational & multi-sensor state (no guest PII)
        self.stay_status: StayStatus = (
            StayStatus.CHECKED_IN if initial_occupied else StayStatus.CHECKED_OUT
        )
        self.synthetic_stay_ref: str = f"STAY-{room_id}" if initial_occupied else "NONE"
        self.rfid_card_status: RfidCardStatus = (
            RfidCardStatus.INSERTED if initial_occupied else RfidCardStatus.REMOVED
        )
        self.door_status: DoorStatus = DoorStatus.CLOSED
        self.presence_status: PresenceSensorStatus = (
            PresenceSensorStatus.DETECTED if initial_occupied else PresenceSensorStatus.CLEAR
        )
        self.operational_mode: OperationalMode = OperationalMode.NORMAL
        self.physical_status: PhysicalOccupancyStatus = (
            PhysicalOccupancyStatus.OCCUPIED if initial_occupied else PhysicalOccupancyStatus.VACANT
        )
        self.occupancy_uncertainty_reason: str | None = None
        self.last_signal_at: datetime | None = initial_timestamp

    def _validate_timestamp(self, timestamp: datetime) -> None:
        if self.last_changed_at is not None and timestamp < self.last_changed_at:
            raise ValueError("Occupancy timestamp cannot move backwards.")

    def _evaluate_physical_status(self, timestamp: datetime, reason: str) -> OccupancyEvent | None:
        """Fuse stay, RFID card, door, presence, and mode into physical occupancy status.

        Design principles:
        - Check-in alone does not prove physical occupancy.
        - Check-out alone does not prove physical vacancy if presence is detected.
        - RFID card insertion alone does not prevent vacancy when independent evidence confirms empty.
        - Stale, unavailable, or conflicting sensor evidence results in UNCERTAIN (no disruptive shutoff).
        """
        prev_occupied = self.is_occupied
        self.last_signal_at = timestamp

        if self.presence_status in (PresenceSensorStatus.STALE, PresenceSensorStatus.UNAVAILABLE):
            self.physical_status = PhysicalOccupancyStatus.UNCERTAIN
            self.occupancy_uncertainty_reason = (
                f"Presence sensor evidence is {self.presence_status.value.lower()}; avoiding routine shutoff."
            )
            self.is_occupied = False
            self.unoccupied_since = None
        elif self.presence_status == PresenceSensorStatus.DETECTED:
            if (
                self.stay_status == StayStatus.CHECKED_OUT
                and self.operational_mode == OperationalMode.NORMAL
            ):
                self.physical_status = PhysicalOccupancyStatus.UNCERTAIN
                self.occupancy_uncertainty_reason = (
                    "Checked out while presence is still detected; holding energy-saving shutoff."
                )
                self.is_occupied = False
                self.unoccupied_since = None
            else:
                self.physical_status = PhysicalOccupancyStatus.OCCUPIED
                self.occupancy_uncertainty_reason = None
                self.is_occupied = True
                self.unoccupied_since = None
        else:
            # Presence is CLEAR
            if self.door_status == DoorStatus.OPEN:
                self.physical_status = PhysicalOccupancyStatus.UNCERTAIN
                self.occupancy_uncertainty_reason = (
                    "Door is open with no confirmed presence; awaiting door closure."
                )
                self.is_occupied = False
                self.unoccupied_since = None
            else:
                self.physical_status = PhysicalOccupancyStatus.VACANT
                if self.rfid_card_status == RfidCardStatus.INSERTED:
                    self.occupancy_uncertainty_reason = (
                        "Spare RFID card left in room while door is closed and presence is clear."
                    )
                else:
                    self.occupancy_uncertainty_reason = None
                self.is_occupied = False
                if self.unoccupied_since is None:
                    self.unoccupied_since = timestamp

        if self.is_occupied != prev_occupied:
            self.last_changed_at = timestamp
            event = OccupancyEvent(
                timestamp=timestamp,
                room_id=self.room_id,
                previous_state=prev_occupied,
                new_state=self.is_occupied,
                reason=reason,
            )
            self.events.append(event)
            return event
        return None

    def check_in(
        self,
        timestamp: datetime,
        stay_ref: str | None = None,
        reason: str = "guest_check_in",
    ) -> OccupancyEvent | None:
        """Record synthetic guest check-in without assuming immediate physical presence."""
        self._validate_timestamp(timestamp)
        self.stay_status = StayStatus.CHECKED_IN
        self.synthetic_stay_ref = stay_ref or f"STAY-{self.room_id}"
        return self._evaluate_physical_status(timestamp, reason)

    def check_out(
        self,
        timestamp: datetime,
        reason: str = "guest_check_out",
    ) -> OccupancyEvent | None:
        """Record guest check-out without assuming the room is physically empty."""
        self._validate_timestamp(timestamp)
        self.stay_status = StayStatus.CHECKED_OUT
        self.synthetic_stay_ref = "NONE"
        return self._evaluate_physical_status(timestamp, reason)

    def set_rfid_card(
        self,
        status: RfidCardStatus,
        timestamp: datetime,
        reason: str = "rfid_card_event",
    ) -> OccupancyEvent | None:
        """Update virtual RFID energy-card holder state."""
        self._validate_timestamp(timestamp)
        self.rfid_card_status = status
        return self._evaluate_physical_status(timestamp, reason)

    def set_presence(
        self,
        status: PresenceSensorStatus,
        timestamp: datetime,
        reason: str = "presence_sensor_event",
    ) -> OccupancyEvent | None:
        """Update simulated presence sensor state."""
        self._validate_timestamp(timestamp)
        self.presence_status = status
        return self._evaluate_physical_status(timestamp, reason)

    def set_door(
        self,
        status: DoorStatus,
        timestamp: datetime,
        reason: str = "door_sensor_event",
    ) -> OccupancyEvent | None:
        """Update simulated magnetic door contact state."""
        self._validate_timestamp(timestamp)
        self.door_status = status
        return self._evaluate_physical_status(timestamp, reason)

    def set_operational_mode(
        self,
        mode: OperationalMode,
        timestamp: datetime,
        reason: str = "operational_mode_change",
    ) -> OccupancyEvent | None:
        """Set room operational mode (NORMAL, HOUSEKEEPING, MAINTENANCE)."""
        self._validate_timestamp(timestamp)
        self.operational_mode = mode
        return self._evaluate_physical_status(timestamp, reason)

    def set_occupied(
        self,
        occupied: bool,
        timestamp: datetime,
        reason: str = "simulated_occupancy_change",
    ) -> OccupancyEvent | None:
        """Backward-compatible helper aligning stay, RFID, door, and presence with a binary occupancy update."""
        self._validate_timestamp(timestamp)
        self.stay_status = StayStatus.CHECKED_IN if occupied else StayStatus.CHECKED_OUT
        self.synthetic_stay_ref = f"STAY-{self.room_id}" if occupied else "NONE"
        self.rfid_card_status = RfidCardStatus.INSERTED if occupied else RfidCardStatus.REMOVED
        self.door_status = DoorStatus.CLOSED
        self.presence_status = (
            PresenceSensorStatus.DETECTED if occupied else PresenceSensorStatus.CLEAR
        )
        return self._evaluate_physical_status(timestamp, reason)

    def is_vacant_beyond_delay(self, current_time: datetime) -> bool:
        """Return True only if physical vacancy is confirmed for at least vacancy_delay_seconds."""
        if (
            self.physical_status != PhysicalOccupancyStatus.VACANT
            or self.is_occupied
            or self.unoccupied_since is None
        ):
            return False
        elapsed = (current_time - self.unoccupied_since).total_seconds()
        return elapsed >= self.vacancy_delay_seconds


def generate_occupancy_schedule(
    room_ids: list[str],
    start_time: datetime,
    num_steps: int,
    interval_seconds: int,
    seed: int = 42,
    initial_occupied_prob: float = 0.7,
    transition_prob: float = 0.15,
) -> dict[str, list[tuple[datetime, bool]]]:
    """Generate a reproducible simulated occupancy schedule using a seeded RNG."""
    if num_steps <= 0:
        raise ValueError("num_steps must be positive.")
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be positive.")

    rng = random.Random(seed)
    schedule: dict[str, list[tuple[datetime, bool]]] = {}

    for room_id in room_ids:
        occupied = rng.random() < initial_occupied_prob
        room_events: list[tuple[datetime, bool]] = []
        for step in range(num_steps):
            ts = start_time + timedelta(seconds=step * interval_seconds)
            if step > 0 and rng.random() < transition_prob:
                occupied = not occupied
            room_events.append((ts, occupied))
        schedule[room_id] = room_events

    return schedule
