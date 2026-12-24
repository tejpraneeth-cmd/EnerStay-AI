"""Time-based energy accumulation (kWh) with duplicate & out-of-order timestamp protection."""

from datetime import datetime

from .models import validate_finite_number
from .tariff import TariffConfig, calculate_electricity_cost


class EnergyAccumulator:
    """Accumulates energy (kWh) from timestamped power readings (W) using actual elapsed time."""

    def __init__(self, tariff: TariffConfig | None = None) -> None:
        self.tariff = tariff or TariffConfig()
        self._last_timestamp: dict[tuple[str, str], datetime] = {}
        self._appliance_kwh: dict[tuple[str, str], float] = {}
        self._room_kwh: dict[str, float] = {}
        self._total_kwh: float = 0.0

    def record_power(
        self,
        room_id: str,
        appliance_id: str,
        timestamp: datetime,
        power_w: float,
    ) -> float:
        """Accumulate interval energy (kWh) for an appliance and return the interval kWh.

        - On the first reading for an appliance, initializes its clock and returns 0.0 kWh.
        - On a duplicate timestamp (timestamp == last_timestamp), returns 0.0 kWh to prevent
          double-counting.
        - On an out-of-order timestamp (timestamp < last_timestamp), raises ValueError.
        """
        if not isinstance(timestamp, datetime):
            raise ValueError("timestamp must be a datetime instance.")
        p_w = validate_finite_number(power_w, "power_w")
        if p_w < 0:
            raise ValueError("power_w cannot be negative.")

        key = (room_id, appliance_id)
        prev_ts = self._last_timestamp.get(key)

        if prev_ts is None:
            self._last_timestamp[key] = timestamp
            self._appliance_kwh.setdefault(key, 0.0)
            self._room_kwh.setdefault(room_id, 0.0)
            return 0.0

        try:
            elapsed_seconds = (timestamp - prev_ts).total_seconds()
        except TypeError as exc:
            raise ValueError(
                "Cannot mix timezone-aware and naive timestamps."
            ) from exc

        if elapsed_seconds < 0:
            raise ValueError(
                f"Out-of-order timestamp for {room_id}/{appliance_id}: "
                f"{timestamp.isoformat()} < {prev_ts.isoformat()}."
            )
        if elapsed_seconds == 0:
            # Duplicate timestamp: prevent duplicate energy accumulation
            return 0.0

        elapsed_hours = elapsed_seconds / 3600.0
        interval_kwh = (p_w / 1000.0) * elapsed_hours

        self._last_timestamp[key] = timestamp
        self._appliance_kwh[key] = self._appliance_kwh.get(key, 0.0) + interval_kwh
        self._room_kwh[room_id] = self._room_kwh.get(room_id, 0.0) + interval_kwh
        self._total_kwh += interval_kwh

        return round(interval_kwh, 8)

    def get_appliance_energy_kwh(self, room_id: str, appliance_id: str) -> float:
        """Return cumulative energy in kWh for a specific appliance."""
        return round(self._appliance_kwh.get((room_id, appliance_id), 0.0), 6)

    def get_room_energy_kwh(self, room_id: str) -> float:
        """Return cumulative energy in kWh for a specific room."""
        return round(self._room_kwh.get(room_id, 0.0), 6)

    def get_total_energy_kwh(self) -> float:
        """Return cumulative energy in kWh across the entire hotel."""
        return round(self._total_kwh, 6)

    def get_total_cost_inr(self) -> float:
        """Return estimated total electricity cost in INR."""
        return calculate_electricity_cost(self._total_kwh, self.tariff)
