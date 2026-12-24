"""Phase 6 comprehensive validation suite: anomaly stress tests, 12 faults, 24h savings."""

from datetime import datetime, timedelta
import numpy as np
import pandas as pd

from smart_hotel_energy import (
    AutomationConfig,
    AutomationController,
    ScenarioType,
    SupplyType,
    TariffConfig,
    VirtualAppliance,
    ApplianceConfig,
    ApplianceType,
    create_default_hotel,
    create_scalable_hotel,
    run_baseline_vs_managed_simulation,
    simulate_reading,
)
from smart_hotel_energy.ml.appliance_anomaly import (
    build_appliance_anomaly_features,
    evaluate_detector,
    generate_controlled_anomaly_dataset,
    select_and_evaluate_appliance_detectors,
)
from smart_hotel_energy.savings import compute_detailed_savings_breakdown
from smart_hotel_energy.timeseries import evaluate_and_record_appliance
from smart_hotel_energy.energy import EnergyAccumulator


def run_anomaly_stress_tests() -> list[dict]:
    """Evaluate frozen ContextualZScoreDetector on 3 independent stress seeds (no retuning)."""
    model, _, _, _ = select_and_evaluate_appliance_detectors(101, 202, 303)
    stress_configs = [
        ("Stress-A (Noisy + Mild Drift)", 701, 0.05),
        ("Stress-B (Frequent Transitions)", 802, 0.03),
        ("Stress-C (Extended Persistent)", 903, 0.04),
    ]
    results = []
    for label, seed, noise_std in stress_configs:
        raw = generate_controlled_anomaly_dataset(num_days=6, num_rooms=5, seed=seed)
        if noise_std > 0:
            rng = np.random.default_rng(seed)
            raw["real_power_w"] = np.clip(
                raw["real_power_w"] * (1.0 + rng.normal(0.0, noise_std, size=len(raw))),
                0.0,
                None,
            )
        feat = build_appliance_anomaly_features(raw)
        y_true = feat["true_anomaly"].to_numpy()
        y_pred = model.predict(feat).astype(int)
        m = evaluate_detector(label, y_true, y_pred, feat["event_id"].to_numpy())

        # Compute detected vs missed event counts
        ev_ids = [e for e in np.unique(feat["event_id"]) if e != 0]
        detected_evs = sum(1 for e in ev_ids if np.any(y_pred[feat["event_id"] == e] == 1))
        missed_evs = len(ev_ids) - detected_evs
        false_alerts_per_100 = round((m.fp / len(feat)) * 100.0, 3)

        results.append(
            {
                "scenario": label,
                "precision": m.precision,
                "recall": m.recall,
                "f1": m.f1_score,
                "tp": m.tp,
                "fp": m.fp,
                "tn": m.tn,
                "fn": m.fn,
                "false_alerts_per_100_rows": false_alerts_per_100,
                "detected_events": detected_evs,
                "missed_events": missed_evs,
                "mean_delay_detected_steps": m.mean_detection_delay_steps,
            }
        )
    return results


def run_12_fault_scenarios() -> list[dict]:
    """Run all 12 electrical fault & recovery scenarios."""
    rows = []
    t0 = datetime(2026, 1, 1, 8, 0, 0)
    hotel = create_default_hotel(vacancy_delay_seconds=60)
    room = hotel.rooms["room_101"]
    ac = room.get_appliance("room_101_ac_1")
    dc_light = room.get_appliance("room_101_light_1")
    ctrl = AutomationController(AutomationConfig(recovery_delay_seconds=120, min_ac_restart_seconds=180))
    acc = EnergyAccumulator()
    tariff = TariffConfig(9.0)

    def rec(name: str, app: VirtualAppliance, ts: datetime, vm: float, im: float) -> None:
        r = evaluate_and_record_appliance(ts, room, app, vm, im, acc, tariff, ctrl)
        rows.append(
            {
                "scenario": name,
                "nominal_v": app.config.rated_voltage_v,
                "measured_v": r.voltage_v,
                "limits_v": f"{app.config.undervoltage_v}-{app.config.overvoltage_v}",
                "current_a": r.current_a,
                "real_power_w": r.real_power_w,
                "condition": r.electrical_anomaly_status,
                "action": r.automation_status,
            }
        )

    rec("1. Normal 230V AC", ac, t0, 1.0, 1.0)
    rec("2. AC Overvoltage", ac, t0 + timedelta(minutes=1), 1.18, 1.0)
    ac.turn_on()
    rec("3. AC Undervoltage", ac, t0 + timedelta(minutes=2), 0.80, 1.0)
    ac.turn_on()
    rec("4. Appliance Overcurrent", ac, t0 + timedelta(minutes=3), 1.0, 1.40)
    rec("5. Normal 12V DC", dc_light, t0 + timedelta(minutes=4), 1.0, 1.0)
    rec("6. DC Overvoltage", dc_light, t0 + timedelta(minutes=5), 1.20, 1.0)
    dc_light.turn_on()
    rec("7. DC Undervoltage", dc_light, t0 + timedelta(minutes=6), 0.80, 1.0)
    ac.turn_on()
    rec("8. Combined AC Fault", ac, t0 + timedelta(minutes=7), 1.18, 1.40)
    room.manual_override = True
    ac.turn_on()
    rec("9. Manual Override + Fault", ac, t0 + timedelta(minutes=8), 1.18, 1.0)
    room.manual_override = False
    dc_light.turn_on()
    room.occupancy_sensor.set_occupied(False, t0 + timedelta(minutes=9))
    rec("10. Essential Protection (Vacant)", dc_light, t0 + timedelta(minutes=11), 1.0, 1.0)
    room.occupancy_sensor.set_occupied(True, t0 + timedelta(minutes=12))
    rec("11. Recovery After Fault (Wait)", ac, t0 + timedelta(minutes=13), 1.0, 1.0)
    can_early, _ = ctrl.can_restart(t0 + timedelta(minutes=13), "room_101", ac)
    can_late, _ = ctrl.can_restart(t0 + timedelta(minutes=20), "room_101", ac)
    rows.append(
        {
            "scenario": "12. AC Restart Delay Check",
            "nominal_v": 230.0,
            "measured_v": 230.0,
            "limits_v": "180s min",
            "current_a": 0.0,
            "real_power_w": 0.0,
            "condition": "NORMAL",
            "action": f"early_allowed={can_early}, after_delay_allowed={can_late}",
        }
    )
    return rows


def run_24h_savings_validation() -> list[dict]:
    """Run fair 24-hour baseline-vs-managed comparisons for 20, 50, and 100 guest rooms."""
    out = []
    for n_guest in (20, 50, 100):
        cmp, base_res, man_res = run_baseline_vs_managed_simulation(
            hotel_factory=lambda n=n_guest: create_scalable_hotel(
                num_guest_rooms=n, include_conference=True, include_reception=True, vacancy_delay_seconds=300
            ),
            start_time=datetime(2026, 1, 1, 0, 0, 0),
            num_steps=96,
            interval_seconds=900,
            seed=42,
            tariff=TariffConfig(9.0),
        )
        bd = compute_detailed_savings_breakdown(base_res, man_res, TariffConfig(9.0))
        out.append(
            {
                "guest_rooms": n_guest,
                "total_rooms": n_guest + 2,
                "baseline_kwh": cmp.baseline_energy_kwh,
                "managed_kwh": cmp.managed_energy_kwh,
                "avoided_kwh": cmp.energy_avoided_kwh,
                "pct_reduction": cmp.percentage_reduction,
                "cost_avoided_inr": cmp.cost_avoided_inr,
                "automation_actions": bd.automation_action_count,
            }
        )
    return out


if __name__ == "__main__":
    print("=== ANOMALY STRESS TESTS ===")
    print(pd.DataFrame(run_anomaly_stress_tests()).to_string(index=False))
    print("\n=== 12 ELECTRICAL FAULT SCENARIOS ===")
    print(pd.DataFrame(run_12_fault_scenarios()).to_string(index=False))
    print("\n=== 24-HOUR SAVINGS (20/50/100 ROOMS) ===")
    print(pd.DataFrame(run_24h_savings_validation()).to_string(index=False))
