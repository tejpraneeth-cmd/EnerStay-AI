"""Mocked ESP32 JSON telemetry adapter implementing SensorAdapterProtocol.

Note: All payloads generated or ingested by this module are software-mocked
telemetry for interface testing only. No physical ESP32 hardware or mains
circuits are connected.
"""

from dataclasses import dataclass
from datetime import datetime

from smart_hotel_energy.electrical import detect_anomalies
from smart_hotel_energy.hotel import Hotel
from smart_hotel_energy.interfaces import SensorAdapterProtocol
from smart_hotel_energy.models import (
    ElectricalReading,
    ScenarioType,
    SupplyType,
    validate_finite_number,
)

REQUIRED_TELEMETRY_FIELDS: tuple[str, ...] = (
    "device_id",
    "room_id",
    "appliance_id",
    "timestamp",
    "supply_type",
    "voltage_v",
    "current_a",
    "real_power_w",
    "source",
    "is_simulated",
)


@dataclass(frozen=True)
class TelemetryValidationReport:
    """Result summary from ingesting a batch of mocked ESP32 JSON payloads."""

    accepted_readings: list[ElectricalReading]
    rejected_reasons: list[str]
    duplicate_count: int
    stale_count: int


class MockESP32Adapter(SensorAdapterProtocol):
    """Mocked ESP32 sensor adapter with strict schema, timestamp, and connection checks."""

    def __init__(
        self,
        hotel: Hotel,
        known_devices: set[str] | None = None,
        max_stale_seconds: int = 300,
    ) -> None:
        self.hotel = hotel
        self.known_devices = known_devices or {"esp32_room_node_01", "esp32_room_node_02"}
        self.max_stale_seconds = max_stale_seconds
        self.is_connected = True
        self._last_seen_ts: dict[str, datetime] = {}
        self._latest_readings: list[ElectricalReading] = []

    @property
    def source_name(self) -> str:
        return "mock_esp32_json_adapter"

    def set_connected(self, connected: bool) -> None:
        self.is_connected = connected

    def read_latest(self) -> list[ElectricalReading]:
        if not self.is_connected:
            raise ConnectionError("Mock ESP32 adapter connection lost.")
        return list(self._latest_readings)

    def ingest_payloads(
        self,
        payloads: list[dict],
        reference_time: datetime | None = None,
    ) -> TelemetryValidationReport:
        """Validate and ingest mocked ESP32 JSON payloads."""
        if not self.is_connected:
            raise ConnectionError("Mock ESP32 adapter connection lost; cannot ingest telemetry.")

        accepted: list[ElectricalReading] = []
        rejected: list[str] = []
        dup_count = 0
        stale_count = 0

        for idx, payload in enumerate(payloads):
            missing = [f for f in REQUIRED_TELEMETRY_FIELDS if f not in payload]
            if missing:
                rejected.append(f"Payload[{idx}]: missing required fields {missing}")
                continue

            device_id = str(payload["device_id"])
            if device_id not in self.known_devices:
                rejected.append(f"Payload[{idx}]: unknown device_id '{device_id}'")
                continue

            room_id = str(payload["room_id"])
            appliance_id = str(payload["appliance_id"])
            if room_id not in self.hotel.rooms:
                rejected.append(f"Payload[{idx}]: unknown room_id '{room_id}'")
                continue

            try:
                appliance = self.hotel.rooms[room_id].get_appliance(appliance_id)
            except KeyError:
                rejected.append(
                    f"Payload[{idx}]: unknown appliance_id '{appliance_id}' in '{room_id}'"
                )
                continue

            try:
                ts = datetime.fromisoformat(str(payload["timestamp"]))
                supply = SupplyType(str(payload["supply_type"]))
                voltage = validate_finite_number(payload["voltage_v"], "voltage_v")
                current = validate_finite_number(payload["current_a"], "current_a")
                power = validate_finite_number(payload["real_power_w"], "real_power_w")
                if voltage < 0 or current < 0 or power < 0:
                    raise ValueError("Negative electrical measurements are invalid.")
                pf_raw = payload.get("power_factor")
                pf = None if pf_raw is None else validate_finite_number(pf_raw, "power_factor")
            except (ValueError, TypeError) as exc:
                rejected.append(f"Payload[{idx}]: invalid value ({exc})")
                continue

            prev_ts = self._last_seen_ts.get(appliance_id)
            if prev_ts is not None:
                if ts == prev_ts:
                    dup_count += 1
                    rejected.append(f"Payload[{idx}]: duplicate timestamp {ts.isoformat()}")
                    continue
                if ts < prev_ts:
                    rejected.append(
                        f"Payload[{idx}]: out-of-order timestamp {ts.isoformat()} < {prev_ts.isoformat()}"
                    )
                    continue

            if reference_time is not None:
                age_s = (reference_time - ts).total_seconds()
                if age_s > self.max_stale_seconds:
                    stale_count += 1
                    rejected.append(f"Payload[{idx}]: stale reading ({age_s:.0f}s old)")
                    continue

            self._last_seen_ts[appliance_id] = ts
            anomalies = detect_anomalies(voltage, current, appliance.config)
            reading = ElectricalReading(
                appliance_id=appliance_id,
                appliance_name=appliance.config.name,
                supply_type=supply,
                voltage_v=voltage,
                current_a=current,
                power_factor=pf,
                real_power_w=power,
                apparent_power_va=(round(voltage * current, 4) if supply == SupplyType.AC else None),
                scenario=ScenarioType.NORMAL,
                anomalies=anomalies,
                timestamp=ts,
                is_simulated=True,
                source=self.source_name,
            )
            accepted.append(reading)

        self._latest_readings = accepted
        return TelemetryValidationReport(
            accepted_readings=accepted,
            rejected_reasons=rejected,
            duplicate_count=dup_count,
            stale_count=stale_count,
        )


def generate_mock_esp32_payloads(
    hotel: Hotel,
    timestamp: datetime,
    device_id: str = "esp32_room_node_01",
    room_limit: int = 2,
) -> list[dict]:
    """Generate mock ESP32 JSON telemetry payloads for demonstration."""
    payloads: list[dict] = []
    for room in list(hotel.rooms.values())[:room_limit]:
        for app in room.appliances:
            cfg = app.config
            i_val = cfg.rated_current_a if app.is_enabled else 0.0
            pf = None if cfg.supply_type == SupplyType.DC else cfg.power_factor
            p_val = round(cfg.rated_voltage_v * i_val * (1.0 if pf is None else pf), 4)
            payloads.append(
                {
                    "device_id": device_id,
                    "room_id": room.room_id,
                    "appliance_id": cfg.appliance_id,
                    "timestamp": timestamp.isoformat(),
                    "supply_type": cfg.supply_type.value,
                    "voltage_v": cfg.rated_voltage_v,
                    "current_a": i_val,
                    "power_factor": pf,
                    "real_power_w": p_val,
                    "energy_kwh": 0.0,
                    "occupancy": room.occupancy_sensor.is_occupied,
                    "source": "mock_esp32_json_generator",
                    "is_simulated": True,
                }
            )
    return payloads
