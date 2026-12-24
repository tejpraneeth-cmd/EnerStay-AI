"""Automated tests for Phase 4 ML pipeline, leakage prevention, and runtime integration."""

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from smart_hotel_energy import (
    RuntimeConfig,
    ScenarioType,
    SimulationRuntime,
    create_default_hotel,
)
from smart_hotel_energy.ml.anomaly import ConsumptionAnomalyDetector
from smart_hotel_energy.ml.baselines import PersistenceBaseline
from smart_hotel_energy.ml.data_generator import generate_historical_datasets
from smart_hotel_energy.ml.features import (
    FORECAST_FEATURE_COLUMNS,
    HORIZON_STEPS_1H,
    TARGET_COLUMN,
    build_forecast_features,
)
from smart_hotel_energy.ml.persistence import load_model_bundle
from smart_hotel_energy.ml.predictor import JoblibEnergyPredictor
from smart_hotel_energy.ml.recommendations import generate_recommendations
from smart_hotel_energy.ml.splitting import chronological_split_with_purge
from smart_hotel_energy.ml.trainer import train_and_evaluate


def test_reproducible_historical_dataset_generation(tmp_path: Path) -> None:
    df1, meta1, _, _ = generate_historical_datasets(
        num_days=2, num_guest_rooms=3, sampling_interval_seconds=900, seed=7, output_dir=tmp_path / "d1", save_appliance_csv=False
    )
    df2, meta2, _, _ = generate_historical_datasets(
        num_days=2, num_guest_rooms=3, sampling_interval_seconds=900, seed=7, output_dir=tmp_path / "d2", save_appliance_csv=False
    )
    pd.testing.assert_frame_equal(df1, df2)
    assert meta1.row_count == 2 * 96
    assert meta1.missing_values_count == 0
    assert meta1.duplicate_keys_count == 0


def test_feature_target_alignment_and_zero_leakage() -> None:
    # Build deterministic synthetic hotel series with strictly increasing interval energy
    n = 30
    df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=n, freq="15min"),
            "hour": [i % 24 for i in range(n)],
            "day_of_week": [0] * n,
            "is_weekend": [0] * n,
            "occupied_rooms": [5] * n,
            "total_rooms": [5] * n,
            "occupancy_rate": [1.0] * n,
            "active_appliances": [10] * n,
            "active_ac_count": [5] * n,
            "synthetic_outdoor_temp_c": [28.0] * n,
            "hotel_power_w": [float(i * 100) for i in range(n)],
            "hotel_interval_energy_kwh": [float(i) for i in range(n)],
            "fault_count": [0] * n,
        }
    )
    feat = build_forecast_features(df, horizon_steps=HORIZON_STEPS_1H, include_target=True)
    assert TARGET_COLUMN not in FORECAST_FEATURE_COLUMNS

    # First valid row corresponds to original index 16:
    # lag1=15, rolling_energy_1h_kwh = 12+13+14+15 = 54
    # target_next_1h_energy_kwh = 17+18+19+20 = 74
    row0 = feat.iloc[0]
    assert row0["hotel_energy_kwh_lag1"] == 15.0
    assert row0["rolling_energy_1h_kwh"] == 54.0
    assert row0["rolling_energy_4h_kwh"] == pytest.approx(sum(range(0, 16)) / 16.0)
    assert row0[TARGET_COLUMN] == 74.0


def test_chronological_split_and_purge_gap() -> None:
    df = pd.DataFrame({"timestamp": pd.date_range("2026-01-01", periods=100, freq="15min"), "val": range(100)})
    tr, va, te = chronological_split_with_purge(df, 0.70, 0.15, purge_steps=4)
    assert len(tr) == 70
    assert tr["timestamp"].max() < va["timestamp"].min()
    assert va["timestamp"].max() < te["timestamp"].min()
    # Purge gap of 4 steps -> 5th step difference
    assert (va["timestamp"].min() - tr["timestamp"].max()).total_seconds() == 5 * 900


def test_persistence_baseline_and_model_training_save_load(tmp_path: Path) -> None:
    df_hist, meta, _, _ = generate_historical_datasets(
        num_days=4, num_guest_rooms=3, sampling_interval_seconds=900, seed=42, output_dir=tmp_path, save_appliance_csv=False
    )
    model_path = tmp_path / "bundle.joblib"
    bundle, saved = train_and_evaluate(
        hotel_df=df_hist,
        trained_total_rooms=meta.total_rooms,
        seed=42,
        output_model_path=model_path,
    )
    assert saved.is_file()
    loaded = load_model_bundle(saved)
    assert loaded is not None
    assert loaded.selected_model_name == bundle.selected_model_name

    # Persistence baseline sanity
    feat = build_forecast_features(df_hist, include_target=True)
    pers = PersistenceBaseline().fit(feat[list(FORECAST_FEATURE_COLUMNS)], feat[TARGET_COLUMN])
    preds = pers.predict(feat[list(FORECAST_FEATURE_COLUMNS)])
    assert np.all(preds >= 0.0)


def test_missing_and_corrupt_model_fallback(tmp_path: Path) -> None:
    assert load_model_bundle(tmp_path / "nonexistent.joblib") is None
    bad_file = tmp_path / "corrupt.joblib"
    bad_file.write_text("not a valid joblib", encoding="utf-8")
    assert load_model_bundle(bad_file) is None

    predictor = JoblibEnergyPredictor(bundle=None)
    assert predictor.is_trained is False
    assert predictor.predict_energy_kwh(pd.DataFrame()) is None


def test_anomaly_detector_evaluation_and_recommendations(tmp_path: Path) -> None:
    df_hist, _, _, _ = generate_historical_datasets(
        num_days=3, num_guest_rooms=3, sampling_interval_seconds=900, seed=11, output_dir=tmp_path, save_appliance_csv=False
    )
    feat = build_forecast_features(df_hist, include_target=False)
    det = ConsumptionAnomalyDetector(contamination=0.05, seed=11).fit(feat.iloc[:100])
    y_true = np.zeros(len(feat.iloc[100:]), dtype=int)
    y_true[0] = 1
    metrics = det.evaluate(feat.iloc[100:], y_true)
    assert 0.0 <= metrics.precision <= 1.0
    assert 0.0 <= metrics.recall <= 1.0

    hotel = create_default_hotel()
    recs = generate_recommendations(
        timestamp=datetime(2026, 1, 1, 12, 0, 0),
        hotel=hotel,
        predicted_next_1h_kwh=20.0,
        ml_anomaly_detected=True,
        current_hotel_power_w=5000.0,
        high_load_threshold_kw=15.0,
    )
    source_types = {r.source_type for r in recs}
    assert "ML_FORECAST" in source_types
    assert "ML_ANOMALY" in source_types
    assert "RULE_BASED" in source_types


def test_live_ml_integration_warmup_dedup_and_protection_independence(tmp_path: Path) -> None:
    # Train quick model on small synthetic dataset
    df_hist, meta, _, _ = generate_historical_datasets(
        num_days=3, num_guest_rooms=3, sampling_interval_seconds=900, seed=42, output_dir=tmp_path, save_appliance_csv=False
    )
    model_path = tmp_path / "live_bundle.joblib"
    train_and_evaluate(df_hist, trained_total_rooms=meta.total_rooms, output_model_path=model_path)

    complete_csv = tmp_path / "complete_history.csv"
    rt = SimulationRuntime(
        RuntimeConfig(
            sampling_interval_seconds=900,
            model_path=str(model_path),
            complete_history_csv=str(complete_csv),
            max_history_records=100,
        )
    )
    # Insufficient history -> warm-up status, no fabricated prediction
    rt.step_once()
    assert rt.last_predicted_next_1h_kwh is None
    assert "Warm-up" in rt.last_prediction_status

    # Preload 20 steps -> prediction becomes available and nonnegative
    rt.preload_warmup_history(20)
    assert rt.last_predicted_next_1h_kwh is not None
    assert rt.last_predicted_next_1h_kwh >= 0.0

    # Duplicate prediction prevention on same step
    pred_count_before = len(rt.prediction_history)
    rt._update_ml_prediction()
    assert len(rt.prediction_history) == pred_count_before

    # Complete history CSV persisted even beyond bounded deque
    assert complete_csv.is_file()
    persisted_df = pd.read_csv(complete_csv)
    assert len(persisted_df) == rt.complete_record_count
    assert rt.complete_record_count > len(rt.history)

    # Electrical protection works even when ML model is missing
    rt_no_ml = SimulationRuntime(RuntimeConfig(model_path=str(tmp_path / "missing.joblib")))
    rt_no_ml.inject_fault("room_101", "room_101_ac_1", ScenarioType.OVERVOLTAGE, duration_steps=1)
    rt_no_ml.step_once()
    assert rt_no_ml.hotel.rooms["room_101"].get_appliance("room_101_ac_1").is_enabled is False
