"""Core domain models for simulated electrical monitoring."""

import math
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


def validate_finite_number(value: float, name: str) -> float:
    """Ensure a numeric input is a finite real number (not bool, NaN, or inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a real number.")
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite (cannot be NaN or infinity).")
    return float(value)


class SupplyType(str, Enum):
    """Electrical supply type for an appliance."""

    AC = "AC"
    DC = "DC"


class ApplianceType(str, Enum):
    """Supported hotel room appliance categories."""

    AC = "AC"
    FAN = "FAN"
    LIGHTING = "LIGHTING"


class ScenarioType(str, Enum):
    """Deterministic simulation test scenarios."""

    NORMAL = "NORMAL"
    OVERVOLTAGE = "OVERVOLTAGE"
    UNDERVOLTAGE = "UNDERVOLTAGE"
    OVERCURRENT = "OVERCURRENT"


class AnomalyType(str, Enum):
    """Electrical anomaly classifications."""

    NORMAL = "NORMAL"
    OVERVOLTAGE = "OVERVOLTAGE"
    UNDERVOLTAGE = "UNDERVOLTAGE"
    OVERCURRENT = "OVERCURRENT"
    EXCESSIVE_POWER = "EXCESSIVE_POWER"


@dataclass(frozen=True)
class ApplianceConfig:
    """Configuration and electrical safety thresholds for a virtual appliance."""

    appliance_id: str
    name: str
    appliance_type: ApplianceType
    supply_type: SupplyType
    rated_voltage_v: float
    rated_current_a: float
    power_factor: float = 1.0
    overvoltage_v: float | None = None
    undervoltage_v: float | None = None
    overcurrent_a: float | None = None
    excessive_power_w: float | None = None
    is_essential: bool = False

    def __post_init__(self) -> None:
        if not self.appliance_id.strip():
            raise ValueError("appliance_id must be a non-empty string.")
        if not self.name.strip():
            raise ValueError("name must be a non-empty string.")

        rated_v = validate_finite_number(self.rated_voltage_v, "rated_voltage_v")
        rated_i = validate_finite_number(self.rated_current_a, "rated_current_a")
        pf = validate_finite_number(self.power_factor, "power_factor")

        if rated_v <= 0:
            raise ValueError("rated_voltage_v must be greater than 0.")
        if rated_i < 0:
            raise ValueError("rated_current_a cannot be negative.")
        if not (0.0 < pf <= 1.0):
            raise ValueError("power_factor must be in the range (0.0, 1.0].")
        if self.supply_type == SupplyType.DC and pf != 1.0:
            raise ValueError("DC appliances must have power_factor equal to 1.0.")

        default_ov = round(rated_v * 1.10, 4)
        default_uv = round(rated_v * 0.90, 4)
        default_oc = round(rated_i * 1.25, 4)
        rated_power = rated_v * rated_i * (1.0 if self.supply_type == SupplyType.DC else pf)
        default_ep = round(rated_power * 1.20, 4)

        ov = default_ov if self.overvoltage_v is None else validate_finite_number(
            self.overvoltage_v, "overvoltage_v"
        )
        uv = default_uv if self.undervoltage_v is None else validate_finite_number(
            self.undervoltage_v, "undervoltage_v"
        )
        oc = default_oc if self.overcurrent_a is None else validate_finite_number(
            self.overcurrent_a, "overcurrent_a"
        )
        ep = default_ep if self.excessive_power_w is None else validate_finite_number(
            self.excessive_power_w, "excessive_power_w"
        )

        if not (0.0 <= uv < rated_v < ov):
            raise ValueError(
                "Voltage thresholds must satisfy 0 <= undervoltage_v < rated_voltage_v < overvoltage_v."
            )
        if rated_i > 0 and oc <= rated_i:
            raise ValueError("overcurrent_a must be greater than rated_current_a.")
        if oc < 0:
            raise ValueError("overcurrent_a cannot be negative.")
        if ep < 0:
            raise ValueError("excessive_power_w cannot be negative.")

        object.__setattr__(self, "rated_voltage_v", rated_v)
        object.__setattr__(self, "rated_current_a", rated_i)
        object.__setattr__(self, "power_factor", pf)
        object.__setattr__(self, "overvoltage_v", ov)
        object.__setattr__(self, "undervoltage_v", uv)
        object.__setattr__(self, "overcurrent_a", oc)
        object.__setattr__(self, "excessive_power_w", ep)


@dataclass(frozen=True)
class ElectricalReading:
    """Single simulated electrical measurement for an appliance."""

    appliance_id: str
    appliance_name: str
    supply_type: SupplyType
    voltage_v: float
    current_a: float
    power_factor: float | None
    real_power_w: float
    apparent_power_va: float | None
    scenario: ScenarioType
    anomalies: tuple[AnomalyType, ...]
    timestamp: datetime | None = None
    is_simulated: bool = True
    source: str = "simulated_virtual_sensor"

    def __post_init__(self) -> None:
        if not self.is_simulated:
            raise ValueError(
                "Only simulated readings are supported; is_simulated must be True."
            )
        validate_finite_number(self.voltage_v, "voltage_v")
        validate_finite_number(self.current_a, "current_a")
        validate_finite_number(self.real_power_w, "real_power_w")
