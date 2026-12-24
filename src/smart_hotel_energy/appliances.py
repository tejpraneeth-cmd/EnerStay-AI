"""Configurable virtual appliances for hotel rooms."""

from .models import ApplianceConfig, ApplianceType, SupplyType


class VirtualAppliance:
    """Represents a controllable virtual electrical appliance."""

    def __init__(self, config: ApplianceConfig, is_enabled: bool = True) -> None:
        self.config = config
        self.is_enabled = is_enabled

    def turn_on(self) -> None:
        """Enable power draw for this virtual appliance."""
        self.is_enabled = True

    def turn_off(self) -> None:
        """Disable power draw for this virtual appliance."""
        self.is_enabled = False


def create_ac_appliance(
    appliance_id: str = "ac_1",
    name: str = "Split Air Conditioner",
    supply_type: SupplyType = SupplyType.AC,
    rated_voltage_v: float = 230.0,
    rated_current_a: float = 6.5,
    power_factor: float = 0.85,
    is_essential: bool = False,
    is_enabled: bool = True,
) -> VirtualAppliance:
    """Create a configurable virtual Air Conditioner appliance."""
    effective_pf = 1.0 if supply_type == SupplyType.DC else power_factor
    config = ApplianceConfig(
        appliance_id=appliance_id,
        name=name,
        appliance_type=ApplianceType.AC,
        supply_type=supply_type,
        rated_voltage_v=rated_voltage_v,
        rated_current_a=rated_current_a,
        power_factor=effective_pf,
        is_essential=is_essential,
    )
    return VirtualAppliance(config=config, is_enabled=is_enabled)


def create_fan_appliance(
    appliance_id: str = "fan_1",
    name: str = "Ceiling Fan",
    supply_type: SupplyType = SupplyType.AC,
    rated_voltage_v: float | None = None,
    rated_current_a: float | None = None,
    power_factor: float = 0.90,
    is_essential: bool = False,
    is_enabled: bool = True,
) -> VirtualAppliance:
    """Create a configurable virtual Fan appliance (AC or DC)."""
    if supply_type == SupplyType.DC:
        voltage = 24.0 if rated_voltage_v is None else rated_voltage_v
        current = 1.5 if rated_current_a is None else rated_current_a
        effective_pf = 1.0
    else:
        voltage = 230.0 if rated_voltage_v is None else rated_voltage_v
        current = 0.35 if rated_current_a is None else rated_current_a
        effective_pf = power_factor

    config = ApplianceConfig(
        appliance_id=appliance_id,
        name=name,
        appliance_type=ApplianceType.FAN,
        supply_type=supply_type,
        rated_voltage_v=voltage,
        rated_current_a=current,
        power_factor=effective_pf,
        is_essential=is_essential,
    )
    return VirtualAppliance(config=config, is_enabled=is_enabled)


def create_lighting_appliance(
    appliance_id: str = "light_1",
    name: str = "LED Room Lighting",
    supply_type: SupplyType = SupplyType.DC,
    rated_voltage_v: float | None = None,
    rated_current_a: float | None = None,
    power_factor: float = 0.95,
    is_essential: bool = True,
    is_enabled: bool = True,
) -> VirtualAppliance:
    """Create a configurable virtual Lighting appliance (DC or AC)."""
    if supply_type == SupplyType.DC:
        voltage = 12.0 if rated_voltage_v is None else rated_voltage_v
        current = 2.0 if rated_current_a is None else rated_current_a
        effective_pf = 1.0
    else:
        voltage = 230.0 if rated_voltage_v is None else rated_voltage_v
        current = 0.10 if rated_current_a is None else rated_current_a
        effective_pf = power_factor

    config = ApplianceConfig(
        appliance_id=appliance_id,
        name=name,
        appliance_type=ApplianceType.LIGHTING,
        supply_type=supply_type,
        rated_voltage_v=voltage,
        rated_current_a=current,
        power_factor=effective_pf,
        is_essential=is_essential,
    )
    return VirtualAppliance(config=config, is_enabled=is_enabled)


def create_default_room_appliances() -> list[VirtualAppliance]:
    """Create a standard set of virtual appliances for a single hotel room."""
    return [
        create_ac_appliance(),
        create_fan_appliance(),
        create_lighting_appliance(),
    ]
