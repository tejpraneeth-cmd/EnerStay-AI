"""Reproducible Pandas time-series dataset generator and CSV exporter."""

from dataclasses import asdict
from datetime import datetime
from pathlib import Path

import pandas as pd

from .hotel import create_default_hotel, create_scalable_hotel
from .occupancy import generate_occupancy_schedule
from .tariff import TariffConfig
from .timeseries import FaultInjection, run_time_series_simulation

FEATURE_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "room_id",
    "room_type",
    "appliance_id",
    "appliance_type",
    "supply_type",
    "occupancy_state",
    "appliance_state",
    "voltage_v",
    "current_a",
    "power_factor",
    "real_power_w",
    "interval_energy_kwh",
    "cumulative_energy_kwh",
    "estimated_cost_inr",
    "source",
    "is_simulated",
)

# Kept separate from FEATURE_COLUMNS to prevent target leakage in future ML tasks.
TARGET_COLUMNS: tuple[str, ...] = (
    "electrical_anomaly_status",
    "automation_status",
)


def generate_timeseries_dataset(
    duration_minutes: int = 30,
    num_rooms: int = 5,
    interval_seconds: int = 60,
    seed: int = 42,
    start_time: datetime | None = None,
    tariff_inr_per_kwh: float = 9.0,
    enable_automation: bool = True,
    fault_injections: list[FaultInjection] | None = None,
    variation_pct: float = 0.01,
) -> pd.DataFrame:
    """Generate a reproducible simulated time-series dataset as a Pandas DataFrame."""
    if duration_minutes <= 0:
        raise ValueError("duration_minutes must be positive.")
    if num_rooms <= 0:
        raise ValueError("num_rooms must be positive.")
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be positive.")

    num_steps = max(1, (duration_minutes * 60) // interval_seconds)
    effective_start = start_time or datetime(2026, 1, 1, 8, 0, 0)

    if num_rooms == 5:
        hotel = create_default_hotel()
    else:
        hotel = create_scalable_hotel(num_guest_rooms=num_rooms)

    schedule = generate_occupancy_schedule(
        room_ids=list(hotel.rooms.keys()),
        start_time=effective_start,
        num_steps=num_steps,
        interval_seconds=interval_seconds,
        seed=seed,
    )

    result = run_time_series_simulation(
        hotel=hotel,
        start_time=effective_start,
        num_steps=num_steps,
        interval_seconds=interval_seconds,
        occupancy_schedule=schedule,
        fault_injections=fault_injections,
        tariff=TariffConfig(rate_inr_per_kwh=tariff_inr_per_kwh),
        enable_automation=enable_automation,
        variation_pct=variation_pct,
        seed=seed,
    )

    rows = [asdict(record) for record in result.records]
    df = pd.DataFrame(rows)
    ordered_cols = list(FEATURE_COLUMNS[:15]) + list(TARGET_COLUMNS) + list(FEATURE_COLUMNS[15:])
    return df[ordered_cols]


def split_features_and_targets(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Separate input features from anomaly/automation labels to prevent target leakage."""
    features = df[list(FEATURE_COLUMNS)].copy()
    targets = df[list(TARGET_COLUMNS)].copy()
    return features, targets


def export_dataset_csv(df: pd.DataFrame, output_path: str | Path) -> Path:
    """Export the generated dataset to a CSV file and return the resolved path."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path
