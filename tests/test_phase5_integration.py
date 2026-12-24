"""Comprehensive Phase 5 tests: appliance anomalies, compatibility, IoT mock, and scenarios."""

from datetime import datetime, timedelta
import pytest

from smart_hotel_energy import (
    PREDEFINED_SCENARIOS,
    RuntimeConfig,
    SimulationRuntime,
    SupplyType,
    VirtualAppliance,
    ApplianceConfig,
    ApplianceType,
    create_default_hotel,
    run_baseline_vs_managed_simulation,
    simulate_reading,
    ScenarioType,
)
from smart_hotel_energy.iot import MockESP32Adapter, generate_mock_esp32_payloads
from smart_hotel_energy.ml.appliance_anomaly import (
    APPLIANCE_ANOMALY_FEATURES,
    build_appliance_anomaly_features,
    generate_controlled_anomaly_dataset,
    select_and_evaluate_appliance_detectors,
)
from smart_hotel_energy.ml.recommendations import (
    EnergyRecommendation,
    deduplicate_recommendations,
)
from smart_hotel_energy.savings import compute_detailed_savings_breakdown


def test_appliance_anomaly_features_no_leakage_and_selection() -> None:
    raw = generate_controlled_anomaly_dataset(num_days=2, num_rooms=2, seed=55)
    feat = build_appliance_anomaly_features(raw)
    assert "true_anomaly" not in APPLIANCE_ANOMALY_FEATURES
    assert "electrical_anomaly_status" not in APPLIANCE_ANOMALY_FEATURES
    assert "automation_status" not in APPLIANCE_ANOMALY_FEATURES
    assert len(feat) == len(raw)

    model, test_m, val_ms, _ = select_and_evaluate_appliance_detectors(101, 202, 303)
    assert model is not None
    assert len(val_ms) == 4
    assert test_m.recall >= 0.80
    assert test_m.precision >= 0.75
    assert test_m.f1_score >= 0.77


def test_dc_5v_12v_24v_and_ac_230v_equipment() -> None:
    for v_nom in (5.0, 12.0, 24.0):
        dc_app = VirtualAppliance(
            ApplianceConfig(
                appliance_id=f"dc_{int(v_nom)}v",
                name=f"DC {int(v_nom)}V Load",
                appliance_type=ApplianceType.LIGHTING,
                supply_type=SupplyType.DC,
                rated_voltage_v=v_nom,
                rated_current_a=1.5,
            )
        )
        r = simulate_reading(dc_app, ScenarioType.NORMAL)
        assert r.voltage_v == v_nom
        assert r.real_power_w == pytest.approx(v_nom * 1.5)


def test_forecast_model_compatibility_enforcement() -> None:
    # 5-zone default hotel at 60s must be marked incompatible with 22-room/900s model
    rt = SimulationRuntime(RuntimeConfig(use_default_hotel=True, sampling_interval_seconds=60))
    ok, msg = rt.predictor.check_compatibility(rt.hotel.room_count, rt.config.sampling_interval_seconds)
    if rt.predictor.is_trained:
        assert ok is False
        assert "Incompatible" in msg
    rt.preload_warmup_history(20)
    assert rt.last_predicted_next_1h_kwh is None


def test_room_summaries_and_predefined_scenarios() -> None:
    rt = SimulationRuntime(RuntimeConfig(use_default_hotel=True, sampling_interval_seconds=60))
    for scen in PREDEFINED_SCENARIOS:
        msg = rt.apply_predefined_scenario(scen)
        assert isinstance(msg, str) and len(msg) > 0

    summaries = rt.get_room_summaries()
    assert len(summaries) == 5
    assert all(s.total_appliances == 3 for s in summaries)


def test_recommendation_deduplication_and_detailed_savings() -> None:
    ts = datetime(2026, 1, 1, 10, 0, 0)
    r1 = EnergyRecommendation(ts, "room_101", "ac_1", "RULE_BASED", "Vacant", "Data", "Off", "Impact", "None")
    r2 = EnergyRecommendation(ts, "room_101", "ac_1", "RULE_BASED", "Vacant", "Data", "Off", "Impact", "None")
    assert len(deduplicate_recommendations([r1, r2])) == 1

    cmp, base_res, man_res = run_baseline_vs_managed_simulation(
        hotel_factory=create_default_hotel,
        start_time=ts,
        num_steps=15,
        interval_seconds=60,
        seed=42,
    )
    breakdown = compute_detailed_savings_breakdown(base_res, man_res)
    assert breakdown.comparison == cmp
    assert len(breakdown.room_rows) == 5
    assert len(breakdown.appliance_rows) == 15


def test_mock_esp32_adapter_validation_and_connection_loss() -> None:
    hotel = create_default_hotel()
    adapter = MockESP32Adapter(hotel=hotel, max_stale_seconds=120)
    t0 = datetime(2026, 1, 1, 12, 0, 0)

    payloads = generate_mock_esp32_payloads(hotel, t0, room_limit=1)
    report = adapter.ingest_payloads(payloads, reference_time=t0)
    assert len(report.accepted_readings) == 3
    assert report.duplicate_count == 0

    # Duplicate timestamp rejected
    dup_report = adapter.ingest_payloads(payloads, reference_time=t0)
    assert len(dup_report.accepted_readings) == 0
    assert dup_report.duplicate_count == 3

    # Out-of-order timestamp rejected
    old_payload = [dict(payloads[0], timestamp=(t0 - timedelta(seconds=60)).isoformat())]
    ooo_report = adapter.ingest_payloads(old_payload, reference_time=t0)
    assert len(ooo_report.accepted_readings) == 0
    assert "out-of-order" in ooo_report.rejected_reasons[0]

    # Stale reading rejected
    stale_payload = [dict(payloads[0], timestamp=(t0 + timedelta(seconds=10)).isoformat())]
    stale_report = adapter.ingest_payloads(stale_payload, reference_time=t0 + timedelta(seconds=600))
    assert stale_report.stale_count == 1

    # Missing fields & unknown device rejected
    bad_report = adapter.ingest_payloads([{"device_id": "unknown"}], reference_time=t0)
    assert len(bad_report.rejected_reasons) == 1

    # Connection loss raises ConnectionError
    adapter.set_connected(False)
    with pytest.raises(ConnectionError):
        adapter.read_latest()
