"""Automated tests for savings analysis, monthly calculator, and dataset generation."""

from datetime import datetime
from pathlib import Path
import pandas as pd

from smart_hotel_energy import (
    FEATURE_COLUMNS,
    TARGET_COLUMNS,
    TariffConfig,
    calculate_monthly_savings_estimate,
    compare_baseline_vs_managed,
    create_default_hotel,
    export_dataset_csv,
    generate_timeseries_dataset,
    run_baseline_vs_managed_simulation,
    split_features_and_targets,
)


def test_baseline_vs_managed_comparison_and_edge_cases() -> None:
    tariff = TariffConfig(rate_inr_per_kwh=9.0)

    # Zero baseline avoids division-by-zero
    zero_cmp = compare_baseline_vs_managed(0.0, 0.0, tariff=tariff)
    assert zero_cmp.percentage_reduction == 0.0
    assert zero_cmp.is_simulated is True

    # Negative savings allowed if managed consumes more
    neg_cmp = compare_baseline_vs_managed(10.0, 12.0, tariff=tariff)
    assert neg_cmp.energy_avoided_kwh == -2.0
    assert neg_cmp.cost_avoided_inr == -18.0
    assert neg_cmp.percentage_reduction == -20.0

    # Full fair baseline-vs-managed simulation
    comparison, _, _ = run_baseline_vs_managed_simulation(
        hotel_factory=lambda: create_default_hotel(vacancy_delay_seconds=120),
        start_time=datetime(2026, 1, 1, 8, 0, 0),
        num_steps=30,
        interval_seconds=60,
        seed=42,
        tariff=tariff,
    )
    assert comparison.baseline_energy_kwh >= comparison.managed_energy_kwh
    assert comparison.energy_avoided_kwh >= 0.0
    assert comparison.is_simulated is True


def test_monthly_savings_calculator_illustrative_scenario() -> None:
    estimate = calculate_monthly_savings_estimate(
        num_rooms=100,
        avoided_power_w_per_room=700.0,
        hours_per_day=4.0,
        days_per_month=30,
        tariff_inr_per_kwh=9.0,
    )
    assert estimate.daily_energy_avoided_kwh == 280.0
    assert estimate.monthly_energy_avoided_kwh == 8400.0
    assert estimate.monthly_cost_avoided_inr == 75600.0
    assert estimate.is_simulated is True


def test_reproducible_dataset_generation_and_csv_export(tmp_path: Path) -> None:
    df1 = generate_timeseries_dataset(duration_minutes=10, num_rooms=5, interval_seconds=60, seed=123)
    df2 = generate_timeseries_dataset(duration_minutes=10, num_rooms=5, interval_seconds=60, seed=123)

    pd.testing.assert_frame_equal(df1, df2)
    assert len(df1) == 10 * 5 * 3  # 10 steps * 5 rooms * 3 appliances
    assert all(df1["is_simulated"])

    features, targets = split_features_and_targets(df1)
    assert list(features.columns) == list(FEATURE_COLUMNS)
    assert list(targets.columns) == list(TARGET_COLUMNS)
    assert "electrical_anomaly_status" not in features.columns
    assert "automation_status" not in features.columns

    csv_path = export_dataset_csv(df1, tmp_path / "sample_dataset.csv")
    assert csv_path.exists()
    loaded = pd.read_csv(csv_path)
    assert len(loaded) == len(df1)
    assert set(FEATURE_COLUMNS).issubset(loaded.columns)
    assert set(TARGET_COLUMNS).issubset(loaded.columns)
