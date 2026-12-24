"""Realistic, reproducible historical hotel dataset generator for ML training.

Note: Synthetic outdoor temperature, cooling demand, occupancy patterns, and
fault events are software-simulated assumptions for academic prototyping, not
real weather measurements, validated thermal models, or actual hotel meter data.
"""

import argparse
import math
import random
from collections.abc import Callable
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from smart_hotel_energy.automation import AutomationConfig, AutomationController
from smart_hotel_energy.energy import EnergyAccumulator
from smart_hotel_energy.hotel import RoomType, create_scalable_hotel
from smart_hotel_energy.models import ApplianceType
from smart_hotel_energy.tariff import TariffConfig
from smart_hotel_energy.timeseries import evaluate_and_record_appliance

from .storage import (
    ChunkedDatasetWriter,
    DatasetMetadata,
    save_dataset_metadata,
    validate_dataset_df,
)


def synthetic_outdoor_temp_c(ts: datetime, day_index: int, rng: random.Random) -> float:
    """Generate a synthetic diurnal + seasonal temperature curve (simulated assumption)."""
    hour = ts.hour + ts.minute / 60.0
    diurnal = 28.0 + 6.0 * math.sin((hour - 9.0) * math.pi / 12.0)
    seasonal = 2.0 * math.sin(day_index * 2.0 * math.pi / 90.0)
    noise = rng.gauss(0.0, 0.6)
    return round(max(18.0, min(42.0, diurnal + seasonal + noise)), 2)


def synthetic_cooling_demand(temp_c: float) -> float:
    """Map synthetic outdoor temperature to a normalized cooling demand factor [0.70, 1.12]."""
    normalized = (temp_c - 22.0) / 16.0
    return round(max(0.70, min(1.12, 0.72 + 0.40 * normalized)), 4)


def generate_historical_datasets(
    num_days: int = 90,
    num_guest_rooms: int = 20,
    sampling_interval_seconds: int = 900,
    seed: int = 42,
    tariff_inr_per_kwh: float = 9.0,
    output_dir: str | Path = "data",
    dataset_version: str = "v1.0",
    chunk_size_steps: int = 288,
    save_appliance_csv: bool = True,
    progress_callback: Callable[[float, str], None] | None = None,
) -> tuple[pd.DataFrame, DatasetMetadata, Path, Path | None]:
    """Generate hotel-level and appliance-level historical datasets using Phase 1/2 engines.

    Returns:
        (hotel_level_df, metadata, hotel_csv_path, appliance_csv_path_or_none)
    """
    if num_days <= 0:
        raise ValueError("num_days must be positive.")
    if num_guest_rooms <= 0:
        raise ValueError("num_guest_rooms must be positive.")
    if sampling_interval_seconds <= 0:
        raise ValueError("sampling_interval_seconds must be positive.")

    rng = random.Random(seed)
    start_time = datetime(2026, 1, 1, 0, 0, 0)
    steps_per_day = int((24 * 3600) // sampling_interval_seconds)
    total_steps = num_days * steps_per_day

    hotel = create_scalable_hotel(
        num_guest_rooms=num_guest_rooms,
        include_conference=True,
        include_reception=True,
        vacancy_delay_seconds=900,
        name="ML Training Hotel (Simulated)",
    )
    tariff = TariffConfig(rate_inr_per_kwh=tariff_inr_per_kwh)
    accumulator = EnergyAccumulator(tariff=tariff)
    controller = AutomationController(
        config=AutomationConfig(
            recovery_delay_seconds=900,
            min_ac_restart_seconds=900,
            re_enable_on_occupied=True,
            enable_routine_energy_saving=True,
        )
    )

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    hotel_csv_path = out_path / f"hotel_timeseries_{dataset_version}.csv"
    appliance_csv_path = (
        out_path / f"appliance_timeseries_{dataset_version}.csv" if save_appliance_csv else None
    )

    app_writer = ChunkedDatasetWriter(appliance_csv_path) if appliance_csv_path else None
    app_chunk: list[dict] = []
    hotel_rows: list[dict] = []

    # Track per-room occupancy target & remaining stay duration for realistic check-in/out
    room_hold_steps: dict[str, int] = {r_id: 0 for r_id in hotel.rooms}

    for step in range(total_steps):
        ts = start_time + timedelta(seconds=step * sampling_interval_seconds)
        day_index = step // steps_per_day
        hour = ts.hour
        dow = ts.weekday()
        is_weekend = dow >= 5

        temp_c = synthetic_outdoor_temp_c(ts, day_index, rng)
        cool_demand = synthetic_cooling_demand(temp_c)

        occupied_rooms = 0
        active_appliances = 0
        active_ac_count = 0
        step_power_w = 0.0
        step_energy_kwh = 0.0
        step_fault_count = 0

        for room in hotel.rooms.values():
            if room.room_type == RoomType.RECEPTION:
                occupied = True
            elif room.room_type == RoomType.CONFERENCE_ROOM:
                if room_hold_steps[room.room_id] <= 0:
                    in_conf_hours = (9 <= hour <= 17) and not is_weekend
                    occupied = rng.random() < (0.65 if in_conf_hours else 0.05)
                    room_hold_steps[room.room_id] = rng.randint(4, 12)
                else:
                    occupied = room.occupancy_sensor.is_occupied
                    room_hold_steps[room.room_id] -= 1
            else:
                if room_hold_steps[room.room_id] <= 0:
                    # Evening/night guest occupancy higher than midday; weekends higher
                    base_prob = 0.82 if (hour >= 19 or hour <= 7) else 0.35
                    if is_weekend:
                        base_prob = min(0.92, base_prob + 0.12)
                    occupied = rng.random() < base_prob
                    room_hold_steps[room.room_id] = rng.randint(4, 24)
                else:
                    occupied = room.occupancy_sensor.is_occupied
                    room_hold_steps[room.room_id] -= 1

            room.occupancy_sensor.set_occupied(occupied, ts, reason="synthetic_schedule")
            if occupied:
                occupied_rooms += 1

            for appliance in room.appliances:
                v_mult = 1.0 + rng.uniform(-0.015, 0.015)
                i_mult = 1.0 + rng.uniform(-0.02, 0.02)

                if appliance.config.appliance_type == ApplianceType.AC:
                    i_mult *= cool_demand

                # Occasional synthetic electrical fault (~0.15% per step per appliance)
                roll = rng.random()
                if roll < 0.0005:
                    v_mult = 1.18  # Overvoltage
                elif roll < 0.0010:
                    v_mult = 0.80  # Undervoltage
                elif roll < 0.0015:
                    i_mult = 1.40  # Overcurrent
                elif roll < 0.0040 and appliance.config.appliance_type == ApplianceType.AC:
                    i_mult = 1.23  # Abnormal excessive consumption without overcurrent trip

                rec = evaluate_and_record_appliance(
                    timestamp=ts,
                    room=room,
                    appliance=appliance,
                    v_mult=v_mult,
                    i_mult=i_mult,
                    accumulator=accumulator,
                    tariff=tariff,
                    controller=controller,
                )

                step_power_w += rec.real_power_w
                step_energy_kwh += rec.interval_energy_kwh
                if rec.appliance_state:
                    active_appliances += 1
                    if appliance.config.appliance_type == ApplianceType.AC:
                        active_ac_count += 1
                if rec.electrical_anomaly_status != "NORMAL":
                    step_fault_count += 1

                if app_writer is not None:
                    row_dict = asdict(rec)
                    row_dict["synthetic_outdoor_temp_c"] = temp_c
                    row_dict["synthetic_cooling_demand"] = cool_demand
                    app_chunk.append(row_dict)

        hotel_rows.append(
            {
                "timestamp": ts,
                "hour": hour,
                "day_of_week": dow,
                "is_weekend": int(is_weekend),
                "occupied_rooms": occupied_rooms,
                "total_rooms": hotel.room_count,
                "occupancy_rate": round(occupied_rooms / hotel.room_count, 4),
                "active_appliances": active_appliances,
                "active_ac_count": active_ac_count,
                "synthetic_outdoor_temp_c": temp_c,
                "synthetic_cooling_demand": cool_demand,
                "hotel_power_w": round(step_power_w, 4),
                "hotel_interval_energy_kwh": round(step_energy_kwh, 6),
                "hotel_cost_inr": round(step_energy_kwh * tariff_inr_per_kwh, 4),
                "fault_count": step_fault_count,
                "is_simulated": True,
                "source": "simulated_virtual_sensor",
            }
        )

        if app_writer is not None and (len(app_chunk) >= chunk_size_steps * len(hotel.rooms) * 3):
            app_writer.write_chunk(pd.DataFrame(app_chunk))
            app_chunk.clear()

        if progress_callback and (step % max(1, total_steps // 20) == 0):
            progress_callback(step / total_steps, f"Simulated step {step}/{total_steps}")

    if app_writer is not None and app_chunk:
        app_writer.write_chunk(pd.DataFrame(app_chunk))
        app_chunk.clear()

    hotel_df = pd.DataFrame(hotel_rows)
    hotel_df.to_csv(hotel_csv_path, index=False)

    row_count, missing_count, dup_count = validate_dataset_df(
        hotel_df, key_columns=["timestamp"]
    )
    metadata = DatasetMetadata(
        dataset_version=dataset_version,
        created_at=datetime.now().isoformat(timespec="seconds"),
        seed=seed,
        num_days=num_days,
        num_guest_rooms=num_guest_rooms,
        total_rooms=hotel.room_count,
        sampling_interval_seconds=sampling_interval_seconds,
        tariff_inr_per_kwh=tariff_inr_per_kwh,
        row_count=row_count,
        timestamp_start=str(hotel_df["timestamp"].iloc[0]),
        timestamp_end=str(hotel_df["timestamp"].iloc[-1]),
        missing_values_count=missing_count,
        duplicate_keys_count=dup_count,
    )
    save_dataset_metadata(metadata, out_path / f"dataset_metadata_{dataset_version}.json")
    if progress_callback:
        progress_callback(1.0, f"Completed {total_steps} steps ({row_count} hotel rows)")

    return hotel_df, metadata, hotel_csv_path, appliance_csv_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate historical hotel energy dataset.")
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--rooms", type=int, default=20)
    parser.add_argument("--interval", type=int, default=900)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--tariff", type=float, default=9.0)
    parser.add_argument("--out", type=str, default="data")
    parser.add_argument("--no-appliance-csv", action="store_true")
    args = parser.parse_args()

    hotel_df, meta, hotel_csv, app_csv = generate_historical_datasets(
        num_days=args.days,
        num_guest_rooms=args.rooms,
        sampling_interval_seconds=args.interval,
        seed=args.seed,
        tariff_inr_per_kwh=args.tariff,
        output_dir=args.out,
        save_appliance_csv=not args.no_appliance_csv,
    )
    print(f"Hotel dataset saved: {hotel_csv} ({len(hotel_df)} rows)")
    if app_csv:
        print(f"Appliance dataset saved: {app_csv}")
    print(f"Metadata: missing={meta.missing_values_count}, duplicates={meta.duplicate_keys_count}")


if __name__ == "__main__":
    main()
