"""Electrical alert logging, deduplication, and automation event records."""

from dataclasses import dataclass
from datetime import datetime

from .models import AnomalyType


@dataclass(frozen=True)
class ElectricalAlert:
    """Recorded simulated electrical fault or excessive consumption alert."""

    timestamp: datetime
    room_id: str
    appliance_id: str
    alert_type: AnomalyType
    voltage_v: float
    current_a: float
    real_power_w: float
    message: str
    is_simulated: bool = True
    source: str = "simulated_alert_monitor"


@dataclass(frozen=True)
class AutomationEvent:
    """Recorded simulated power-management automation decision."""

    timestamp: datetime
    room_id: str
    appliance_id: str
    previous_state: bool
    new_state: bool
    reason: str
    priority: int
    is_simulated: bool = True
    source: str = "simulated_automation_controller"


class AlertManager:
    """Logs electrical alerts and prevents repeated identical alerts for unresolved faults."""

    def __init__(self) -> None:
        self._active_faults: set[tuple[str, str, AnomalyType]] = set()
        self.alerts: list[ElectricalAlert] = []

    def process_anomalies(
        self,
        timestamp: datetime,
        room_id: str,
        appliance_id: str,
        voltage_v: float,
        current_a: float,
        real_power_w: float,
        active_anomalies: set[AnomalyType],
    ) -> list[ElectricalAlert]:
        """Emit alerts for newly detected faults and clear resolved faults."""
        emitted: list[ElectricalAlert] = []

        # Clear any previously active faults for this appliance that are now resolved
        resolved = [
            key
            for key in self._active_faults
            if key[0] == room_id and key[1] == appliance_id and key[2] not in active_anomalies
        ]
        for key in resolved:
            self._active_faults.remove(key)

        # Emit alert only for newly active faults
        for anomaly in sorted(active_anomalies, key=lambda a: a.value):
            if anomaly == AnomalyType.NORMAL:
                continue
            key = (room_id, appliance_id, anomaly)
            if key not in self._active_faults:
                self._active_faults.add(key)
                alert = ElectricalAlert(
                    timestamp=timestamp,
                    room_id=room_id,
                    appliance_id=appliance_id,
                    alert_type=anomaly,
                    voltage_v=voltage_v,
                    current_a=current_a,
                    real_power_w=real_power_w,
                    message=(
                        f"[SIMULATED] {anomaly.value} in {room_id}/{appliance_id}: "
                        f"V={voltage_v:.2f}V, I={current_a:.2f}A, P={real_power_w:.2f}W"
                    ),
                )
                self.alerts.append(alert)
                emitted.append(alert)

        return emitted

    def is_fault_active(self, room_id: str, appliance_id: str, anomaly: AnomalyType) -> bool:
        """Return True if the specified fault is currently unresolved."""
        return (room_id, appliance_id, anomaly) in self._active_faults
