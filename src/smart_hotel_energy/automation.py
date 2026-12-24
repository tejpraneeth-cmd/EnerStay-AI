"""Rule-based automatic energy management engine.

Priority order:
1. Electrical fault detection and simulated protection requests
2. Essential equipment restrictions
3. Manual override of routine energy-saving automation
4. Occupancy-based energy management (with hysteresis / restart delays)
5. Excessive energy consumption alerts (never auto-turns off occupied AC)
6. Normal operation

Note: All switching actions are software-simulated only; no actual mains
switching is performed.
"""

from dataclasses import dataclass
from datetime import datetime

from .appliances import VirtualAppliance
from .electrical import is_excessive_power
from .events import AlertManager, AutomationEvent
from .hotel import Room
from .models import AnomalyType, ApplianceType, ElectricalReading
from .occupancy import OperationalMode, PhysicalOccupancyStatus


@dataclass(frozen=True)
class AutomationConfig:
    """Timing and policy parameters for rule-based energy management."""

    recovery_delay_seconds: int = 120
    min_ac_restart_seconds: int = 180
    re_enable_on_occupied: bool = True
    enable_routine_energy_saving: bool = True

    def __post_init__(self) -> None:
        if self.recovery_delay_seconds < 0:
            raise ValueError("recovery_delay_seconds cannot be negative.")
        if self.min_ac_restart_seconds < 0:
            raise ValueError("min_ac_restart_seconds cannot be negative.")


class AutomationController:
    """Deterministic rule-based energy management controller."""

    def __init__(
        self,
        config: AutomationConfig | None = None,
        alert_manager: AlertManager | None = None,
    ) -> None:
        self.config = config or AutomationConfig()
        self.alert_manager = alert_manager or AlertManager()
        self.events: list[AutomationEvent] = []
        self._last_turned_off_at: dict[tuple[str, str], datetime] = {}
        self._last_fault_cleared_at: dict[tuple[str, str], datetime] = {}
        self._fault_tripped: set[tuple[str, str]] = set()

    def _set_appliance_state(
        self,
        timestamp: datetime,
        room_id: str,
        appliance: VirtualAppliance,
        new_state: bool,
        reason: str,
        priority: int,
    ) -> AutomationEvent | None:
        prev_state = appliance.is_enabled
        if prev_state == new_state:
            return None

        if new_state:
            appliance.turn_on()
        else:
            appliance.turn_off()
            self._last_turned_off_at[(room_id, appliance.config.appliance_id)] = timestamp

        event = AutomationEvent(
            timestamp=timestamp,
            room_id=room_id,
            appliance_id=appliance.config.appliance_id,
            previous_state=prev_state,
            new_state=new_state,
            reason=reason,
            priority=priority,
        )
        self.events.append(event)
        return event

    def can_restart(
        self,
        timestamp: datetime,
        room_id: str,
        appliance: VirtualAppliance,
    ) -> tuple[bool, str]:
        """Check recovery delay and minimum AC restart interval."""
        key = (room_id, appliance.config.appliance_id)

        if key in self._fault_tripped:
            return False, "Active electrical fault protection interlock."

        fault_cleared_at = self._last_fault_cleared_at.get(key)
        if fault_cleared_at is not None:
            elapsed = (timestamp - fault_cleared_at).total_seconds()
            if elapsed < self.config.recovery_delay_seconds:
                remaining = int(self.config.recovery_delay_seconds - elapsed)
                return False, f"Post-fault recovery delay active ({remaining}s remaining)."

        if appliance.config.appliance_type == ApplianceType.AC:
            last_off = self._last_turned_off_at.get(key)
            if last_off is not None:
                elapsed = (timestamp - last_off).total_seconds()
                if elapsed < self.config.min_ac_restart_seconds:
                    remaining = int(self.config.min_ac_restart_seconds - elapsed)
                    return False, f"Minimum AC restart interval active ({remaining}s remaining)."

        return True, "Ready"

    def evaluate_appliance(
        self,
        timestamp: datetime,
        room: Room,
        appliance: VirtualAppliance,
        reading: ElectricalReading,
    ) -> str:
        """Apply the 6-tier priority rules to a single appliance and return status."""
        aid = appliance.config.appliance_id
        key = (room.room_id, aid)

        electrical_faults = {
            a
            for a in reading.anomalies
            if a in (AnomalyType.OVERVOLTAGE, AnomalyType.UNDERVOLTAGE, AnomalyType.OVERCURRENT)
        }
        excessive = is_excessive_power(reading.real_power_w, appliance.config)

        active_anomalies = set(electrical_faults)
        if excessive:
            active_anomalies.add(AnomalyType.EXCESSIVE_POWER)

        # Always process alerts (manual override must NOT suppress electrical fault alerts)
        self.alert_manager.process_anomalies(
            timestamp=timestamp,
            room_id=room.room_id,
            appliance_id=aid,
            voltage_v=reading.voltage_v,
            current_a=reading.current_a,
            real_power_w=reading.real_power_w,
            active_anomalies=active_anomalies,
        )

        # Priority 1: Electrical fault detection and simulated protection requests
        if electrical_faults:
            self._fault_tripped.add(key)
            fault_names = ", ".join(sorted(f.value for f in electrical_faults))
            self._set_appliance_state(
                timestamp=timestamp,
                room_id=room.room_id,
                appliance=appliance,
                new_state=False,
                reason=f"Simulated protective shutoff due to {fault_names}",
                priority=1,
            )
            return f"PROTECTION_SHUTOFF ({fault_names})"

        # Record fault clearance time if a fault just resolved
        if key in self._fault_tripped:
            self._fault_tripped.remove(key)
            self._last_fault_cleared_at[key] = timestamp

        # If routine energy-saving management is disabled (e.g., baseline run), stop here
        if not self.config.enable_routine_energy_saving:
            if excessive:
                return "EXCESSIVE_POWER_ALERT"
            return "BASELINE_PROTECTION_ONLY"

        # Priority 2: Essential equipment restrictions
        if appliance.config.is_essential:
            if excessive:
                return "ESSENTIAL_PROTECTED_EXCESSIVE_POWER_ALERT"
            return "ESSENTIAL_PROTECTED"

        # Priority 3: Manual override of routine energy-saving automation
        if room.manual_override:
            if excessive:
                return "MANUAL_OVERRIDE_EXCESSIVE_POWER_ALERT"
            return "MANUAL_OVERRIDE"

        # Priority 4: Occupancy-based energy management (with uncertainty & mode awareness)
        if room.occupancy_sensor.physical_status == PhysicalOccupancyStatus.UNCERTAIN:
            if excessive:
                return "OCCUPANCY_UNCERTAIN_EXCESSIVE_POWER_ALERT"
            return "OCCUPANCY_UNCERTAIN_HOLD"

        if room.occupancy_sensor.is_vacant_beyond_delay(timestamp):
            mode = room.occupancy_sensor.operational_mode
            reason = (
                "Maintenance mode vacant energy-saving shutoff"
                if mode == OperationalMode.MAINTENANCE
                else (
                    "Housekeeping completed and room vacant beyond delay"
                    if mode == OperationalMode.HOUSEKEEPING
                    else "Room unoccupied beyond vacancy delay"
                )
            )
            if appliance.is_enabled:
                self._set_appliance_state(
                    timestamp=timestamp,
                    room_id=room.room_id,
                    appliance=appliance,
                    new_state=False,
                    reason=reason,
                    priority=4,
                )
                return "AUTO_OFF_UNOCCUPIED"
            return "OFF_UNOCCUPIED"

        if room.occupancy_sensor.is_occupied and not appliance.is_enabled:
            can_start, _ = self.can_restart(timestamp, room.room_id, appliance)
            if self.config.re_enable_on_occupied and can_start:
                self._set_appliance_state(
                    timestamp=timestamp,
                    room_id=room.room_id,
                    appliance=appliance,
                    new_state=True,
                    reason="Room occupied and restart/recovery delay satisfied",
                    priority=4,
                )
                return "AUTO_ON_OCCUPIED"

        # Priority 5: Excessive energy consumption alerts (do NOT switch off occupied AC)
        if excessive:
            return "EXCESSIVE_POWER_ALERT"

        # Priority 6: Normal operation
        return "NORMAL"
