"""Phase 6 regression tests: lock portability, schema check, IoT recovery, UCI eval, guided demo."""

from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest

from smart_hotel_energy import create_default_hotel
from smart_hotel_energy.iot import MockESP32Adapter, generate_mock_esp32_payloads
from smart_hotel_energy.ml.data_generator import generate_historical_datasets
from smart_hotel_energy.ml.predictor import JoblibEnergyPredictor
from smart_hotel_energy.ml.public_dataset_eval import evaluate_uci_appliances_csv
from smart_hotel_energy.ml.trainer import train_and_evaluate


def test_requirements_lock_has_no_machine_specific_paths() -> None:
    lock_path = Path(__file__).resolve().parent.parent / "requirements-lock.txt"
    text = lock_path.read_text(encoding="utf-8")
    assert "file:///" not in text
    assert "C:/" not in text
    assert "Users" not in text


def test_feature_schema_mismatch_rejected(tmp_path: Path) -> None:
    df_hist, meta, _, _ = generate_historical_datasets(
        num_days=3, num_guest_rooms=3, sampling_interval_seconds=900, seed=42, output_dir=tmp_path, save_appliance_csv=False
    )
    bundle, _ = train_and_evaluate(df_hist, trained_total_rooms=meta.total_rooms, output_model_path=tmp_path / "b.joblib")
    bundle.feature_columns = ("wrong_col",)
    pred = JoblibEnergyPredictor(bundle=bundle)
    ok, msg = pred.check_compatibility(meta.total_rooms, 900)
    assert ok is False
    assert "feature schema" in msg.lower()


def test_mock_esp32_recovery_after_connection_loss() -> None:
    hotel = create_default_hotel()
    adapter = MockESP32Adapter(hotel=hotel)
    t0 = datetime(2026, 1, 1, 12, 0, 0)
    adapter.set_connected(False)
    adapter.set_connected(True)
    payloads = generate_mock_esp32_payloads(hotel, t0, room_limit=1)
    rep = adapter.ingest_payloads(payloads, reference_time=t0)
    assert len(rep.accepted_readings) == 3


def test_uci_offline_evaluator(tmp_path: Path) -> None:
    assert evaluate_uci_appliances_csv(tmp_path / "missing.csv") is None
    dates = pd.date_range("2026-01-01", periods=100, freq="10min")
    df = pd.DataFrame({"date": dates, "Appliances": [100 + (i % 6) * 20 for i in range(100)]})
    csv_path = tmp_path / "uci.csv"
    df.to_csv(csv_path, index=False)
    res = evaluate_uci_appliances_csv(csv_path)
    assert res is not None
    assert res["test_rows"] > 0


def test_guided_demo_buttons_on_overview() -> None:
    app_path = str(Path(__file__).resolve().parent.parent / "app.py")
    at = AppTest.from_file(app_path, default_timeout=15)
    at.run()
    assert not at.exception
    btn = next(b for b in at.button if b.label == "1. Advance 3 Steps")
    btn.click()
    at.run()
    assert not at.exception
    assert at.session_state["runtime"].step_count == 3
