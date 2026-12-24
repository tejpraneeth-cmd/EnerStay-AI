"""Electricity tariff and cost calculation utilities (INR per kWh)."""

from dataclasses import dataclass

from .models import validate_finite_number


@dataclass(frozen=True)
class TariffConfig:
    """Electricity tariff configuration in INR per kWh."""

    rate_inr_per_kwh: float = 9.0

    def __post_init__(self) -> None:
        rate = validate_finite_number(self.rate_inr_per_kwh, "rate_inr_per_kwh")
        if rate < 0:
            raise ValueError("rate_inr_per_kwh cannot be negative.")
        object.__setattr__(self, "rate_inr_per_kwh", rate)


def calculate_electricity_cost(energy_kwh: float, tariff: TariffConfig) -> float:
    """Calculate estimated electricity cost in INR from energy in kWh."""
    kwh = validate_finite_number(energy_kwh, "energy_kwh")
    if kwh < 0:
        raise ValueError("energy_kwh cannot be negative.")
    return round(kwh * tariff.rate_inr_per_kwh, 4)


def project_daily_energy_kwh(average_power_w: float, hours_per_day: float = 24.0) -> float:
    """Project daily energy consumption in kWh from average power in watts."""
    power = validate_finite_number(average_power_w, "average_power_w")
    hours = validate_finite_number(hours_per_day, "hours_per_day")
    if power < 0:
        raise ValueError("average_power_w cannot be negative.")
    if not (0.0 <= hours <= 24.0):
        raise ValueError("hours_per_day must be between 0 and 24.")
    return round((power / 1000.0) * hours, 4)


def project_monthly_energy_kwh(daily_energy_kwh: float, days_per_month: int = 30) -> float:
    """Project monthly energy consumption in kWh from daily energy in kWh."""
    daily = validate_finite_number(daily_energy_kwh, "daily_energy_kwh")
    if daily < 0:
        raise ValueError("daily_energy_kwh cannot be negative.")
    if days_per_month <= 0 or days_per_month > 31:
        raise ValueError("days_per_month must be between 1 and 31.")
    return round(daily * days_per_month, 4)
