"""Thread-safe server-side runtime service wrapping SimulationRuntime."""

import io
import threading
from dataclasses import asdict
from datetime import datetime

import pandas as pd

from smart_hotel_energy.hotel import create_default_hotel, create_scalable_hotel
from smart_hotel_energy.models import ScenarioType, SupplyType
from smart_hotel_energy.occupancy import (
    DoorStatus,
    OperationalMode,
    PresenceSensorStatus,
    RfidCardStatus,
    StayStatus,
)
from smart_hotel_energy.runtime import (
    PREDEFINED_SCENARIOS,
    RuntimeConfig,
    RuntimeStatus,
    SimulationRuntime,
)
from smart_hotel_energy.savings import (
    DetailedSavingsBreakdown,
    calculate_monthly_savings_estimate,
    compute_detailed_savings_breakdown,
    run_baseline_vs_managed_simulation,
)
from smart_hotel_energy.tariff import TariffConfig


class RuntimeService:
    """Single source of truth managing the active SimulationRuntime on the server."""

    def __init__(self, config: RuntimeConfig | None = None) -> None:
        self._lock = threading.RLock()
        self.runtime = SimulationRuntime(config or RuntimeConfig())
        self.last_savings: DetailedSavingsBreakdown | None = None

    def control(self, action: str) -> dict:
        with self._lock:
            if action == "start":
                self.runtime.start()
                if self.runtime.step_count == 0:
                    self.runtime.step_once()
            elif action == "pause":
                self.runtime.pause()
            elif action == "resume":
                self.runtime.resume()
            elif action == "stop":
                self.runtime.stop()
            elif action == "reset":
                self.runtime.reset()
                self.last_savings = None
            elif action == "step":
                self.runtime.step_once()
            else:
                raise ValueError(f"Unsupported action: {action}")
            return self.get_snapshot()

    def tick_if_running(self) -> None:
        with self._lock:
            if self.runtime.status == RuntimeStatus.RUNNING:
                self.runtime.tick_if_running()

    def preload_warmup(self, steps: int = 20) -> dict:
        with self._lock:
            self.runtime.preload_warmup_history(steps)
            return self.get_snapshot()

    def update_config(
        self,
        use_default_hotel: bool,
        num_guest_rooms: int,
        sampling_interval_seconds: int,
        simulation_speed: float,
        tariff_inr_per_kwh: float,
        enable_automation: bool,
        vacancy_delay_seconds: int = 300,
        recovery_delay_seconds: int = 120,
        min_ac_restart_seconds: int = 180,
    ) -> dict:
        with self._lock:
            new_cfg = RuntimeConfig(
                hotel_name=self.runtime.config.hotel_name,
                use_default_hotel=use_default_hotel,
                num_guest_rooms=num_guest_rooms,
                sampling_interval_seconds=sampling_interval_seconds,
                simulation_speed=simulation_speed,
                seed=self.runtime.config.seed,
                tariff_inr_per_kwh=tariff_inr_per_kwh,
                vacancy_delay_seconds=vacancy_delay_seconds,
                recovery_delay_seconds=recovery_delay_seconds,
                min_ac_restart_seconds=min_ac_restart_seconds,
                enable_automation=enable_automation,
                model_path=self.runtime.config.model_path,
            )
            self.runtime.reset(new_cfg)
            self.last_savings = None
            return self.get_snapshot()

    def set_occupancy(self, room_id: str, occupied: bool) -> dict:
        with self._lock:
            if room_id not in self.runtime.hotel.rooms:
                raise KeyError(f"Unknown room_id: {room_id}")
            self.runtime.set_room_occupancy(room_id, occupied)
            return self.get_snapshot()

    def set_room_operational(
        self,
        room_id: str,
        stay_status: str | None = None,
        rfid_card_status: str | None = None,
        door_status: str | None = None,
        presence_status: str | None = None,
        operational_mode: str | None = None,
    ) -> dict:
        with self._lock:
            if room_id not in self.runtime.hotel.rooms:
                raise KeyError(f"Unknown room_id: {room_id}")
            self.runtime.set_room_operational_signals(
                room_id=room_id,
                stay_status=StayStatus(stay_status) if stay_status is not None else None,
                rfid_card_status=RfidCardStatus(rfid_card_status) if rfid_card_status is not None else None,
                door_status=DoorStatus(door_status) if door_status is not None else None,
                presence_status=PresenceSensorStatus(presence_status) if presence_status is not None else None,
                operational_mode=OperationalMode(operational_mode) if operational_mode is not None else None,
            )
            return self.get_snapshot()

    def set_override(self, room_id: str, manual_override: bool) -> dict:
        with self._lock:
            if room_id not in self.runtime.hotel.rooms:
                raise KeyError(f"Unknown room_id: {room_id}")
            self.runtime.set_room_manual_override(room_id, manual_override)
            return self.get_snapshot()

    def control_appliance(self, room_id: str, appliance_id: str, turn_on: bool) -> dict:
        with self._lock:
            if room_id not in self.runtime.hotel.rooms:
                raise KeyError(f"Unknown room_id: {room_id}")
            accepted, reason = self.runtime.request_appliance_state(room_id, appliance_id, turn_on)
            return {
                "accepted": accepted,
                "reason": reason,
                "state": self.get_snapshot(),
            }

    def inject_fault(
        self,
        room_id: str,
        appliance_id: str | None,
        scenario: str,
        duration_steps: int,
    ) -> dict:
        with self._lock:
            if room_id not in self.runtime.hotel.rooms:
                raise KeyError(f"Unknown room_id: {room_id}")
            scen = (
                ScenarioType(scenario)
                if scenario in ("OVERVOLTAGE", "UNDERVOLTAGE", "OVERCURRENT")
                else scenario
            )
            self.runtime.inject_fault(room_id, appliance_id, scen, duration_steps=duration_steps)
            self.runtime.step_once()
            return self.get_snapshot()

    def apply_predefined(self, scenario: str) -> dict:
        with self._lock:
            msg = self.runtime.apply_predefined_scenario(scenario)
            return {"message": msg, "state": self.get_snapshot()}

    def recover_faults(self) -> dict:
        with self._lock:
            self.runtime.active_injections.clear()
            self.runtime.step_once()
            return self.get_snapshot()

    def run_savings_comparison(self, duration_minutes: int) -> dict:
        with self._lock:
            cfg = self.runtime.config

            def hotel_factory():
                if cfg.use_default_hotel:
                    return create_default_hotel(
                        name=cfg.hotel_name, vacancy_delay_seconds=cfg.vacancy_delay_seconds
                    )
                return create_scalable_hotel(
                    num_guest_rooms=cfg.num_guest_rooms,
                    include_conference=True,
                    include_reception=True,
                    vacancy_delay_seconds=cfg.vacancy_delay_seconds,
                )

            tariff = TariffConfig(rate_inr_per_kwh=cfg.tariff_inr_per_kwh)
            _, base_res, man_res = run_baseline_vs_managed_simulation(
                hotel_factory=hotel_factory,
                start_time=datetime(2026, 1, 1, 8, 0, 0),
                num_steps=duration_minutes,
                interval_seconds=60,
                seed=cfg.seed,
                tariff=tariff,
            )
            self.last_savings = compute_detailed_savings_breakdown(base_res, man_res, tariff=tariff)
            return self.get_snapshot()

    def project_monthly_savings(
        self,
        num_rooms: int,
        avoided_power_w_per_room: float,
        hours_per_day: float,
        days_per_month: int,
        tariff_inr_per_kwh: float,
    ) -> dict:
        est = calculate_monthly_savings_estimate(
            num_rooms=num_rooms,
            avoided_power_w_per_room=avoided_power_w_per_room,
            hours_per_day=hours_per_day,
            days_per_month=days_per_month,
            tariff_inr_per_kwh=tariff_inr_per_kwh,
        )
        return asdict(est)

    def export_report_csv(self, report_type: str) -> tuple[str, str]:
        """Generate simulated CSV content and filename for download."""
        with self._lock:
            rt = self.runtime
            buf = io.StringIO()
            if report_type == "readings":
                df = rt.get_history_df()
                if df.empty:
                    df = pd.DataFrame([{"note": "No simulation readings yet", "is_simulated": True}])
                df.to_csv(buf, index=False)
                return buf.getvalue(), "simulated_electrical_readings.csv"
            if report_type == "energy":
                rows = [
                    {
                        "room_id": r_id,
                        "energy_kwh": rt.accumulator.get_room_energy_kwh(r_id),
                        "estimated_cost_inr": round(
                            rt.accumulator.get_room_energy_kwh(r_id) * rt.tariff.rate_inr_per_kwh, 4
                        ),
                        "is_simulated": True,
                    }
                    for r_id in rt.hotel.rooms
                ]
                pd.DataFrame(rows).to_csv(buf, index=False)
                return buf.getvalue(), "simulated_energy_totals.csv"
            if report_type == "faults":
                rows = [
                    {
                        "timestamp": a.timestamp.isoformat(),
                        "room_id": a.room_id,
                        "appliance_id": a.appliance_id,
                        "alert_type": a.alert_type.value,
                        "voltage_v": a.voltage_v,
                        "current_a": a.current_a,
                        "real_power_w": a.real_power_w,
                        "message": a.message,
                        "is_simulated": True,
                    }
                    for a in rt.controller.alert_manager.alerts
                ]
                df = pd.DataFrame(rows) if rows else pd.DataFrame([{"note": "No faults recorded", "is_simulated": True}])
                df.to_csv(buf, index=False)
                return buf.getvalue(), "simulated_electrical_faults.csv"
            if report_type == "events":
                rows = [
                    {
                        "timestamp": e.timestamp.isoformat(),
                        "room_id": e.room_id,
                        "appliance_id": e.appliance_id,
                        "previous_state": e.previous_state,
                        "new_state": e.new_state,
                        "reason": e.reason,
                        "priority": e.priority,
                        "is_simulated": True,
                    }
                    for e in rt.controller.events
                ]
                df = pd.DataFrame(rows) if rows else pd.DataFrame([{"note": "No events recorded", "is_simulated": True}])
                df.to_csv(buf, index=False)
                return buf.getvalue(), "simulated_automation_events.csv"
            if report_type == "savings":
                if self.last_savings is not None:
                    df = pd.DataFrame([asdict(self.last_savings.comparison)])
                else:
                    df = pd.DataFrame([{"note": "Run Savings Comparison first", "is_simulated": True}])
                df.to_csv(buf, index=False)
                return buf.getvalue(), "simulated_savings_comparison.csv"
            raise KeyError(f"Unknown report type: {report_type}")

    def get_snapshot(self) -> dict:
        with self._lock:
            rt = self.runtime
            latest = rt.get_latest_records()
            latest_by_app = {r.appliance_id: r for r in latest}
            summaries = {s.room_id: s for s in rt.get_room_summaries()}

            total_power_w = sum(r.real_power_w for r in latest)
            ac_power_w = sum(r.real_power_w for r in latest if r.supply_type == SupplyType.AC.value)
            dc_power_w = sum(r.real_power_w for r in latest if r.supply_type == SupplyType.DC.value)

            is_compat, compat_msg = rt.predictor.check_compatibility(
                rt.hotel.room_count, rt.config.sampling_interval_seconds
            )
            bundle = rt.predictor.bundle

            rooms_payload = []
            for room in rt.hotel.rooms.values():
                s = summaries[room.room_id]
                apps_payload = []
                for app in room.appliances:
                    cfg = app.config
                    rec = latest_by_app.get(cfg.appliance_id)
                    rated_pw = round(
                        cfg.rated_voltage_v
                        * cfg.rated_current_a
                        * (1.0 if cfg.supply_type == SupplyType.DC else cfg.power_factor),
                        2,
                    )
                    has_meas = rec is not None
                    apps_payload.append(
                        {
                            "appliance_id": cfg.appliance_id,
                            "name": cfg.name,
                            "appliance_type": cfg.appliance_type.value,
                            "supply_type": cfg.supply_type.value,
                            "nominal_voltage_v": cfg.rated_voltage_v,
                            "rated_current_a": cfg.rated_current_a,
                            "rated_power_w": rated_pw,
                            "rated_power_factor": (None if cfg.supply_type == SupplyType.DC else cfg.power_factor),
                            "overvoltage_v": cfg.overvoltage_v,
                            "undervoltage_v": cfg.undervoltage_v,
                            "overcurrent_a": cfg.overcurrent_a,
                            "excessive_power_w": cfg.excessive_power_w,
                            "is_essential": cfg.is_essential,
                            "is_enabled": app.is_enabled,
                            "has_measurement": has_meas,
                            "requested_state": rec.requested_state if rec else app.is_enabled,
                            "voltage_v": rec.voltage_v if rec else None,
                            "current_a": rec.current_a if rec else None,
                            "power_factor": rec.power_factor if rec else None,
                            "real_power_w": rec.real_power_w if rec else None,
                            "energy_kwh": rt.accumulator.get_appliance_energy_kwh(room.room_id, cfg.appliance_id),
                            "cost_inr": round(
                                rt.accumulator.get_appliance_energy_kwh(room.room_id, cfg.appliance_id)
                                * rt.tariff.rate_inr_per_kwh,
                                4,
                            ),
                            "anomaly_status": rec.electrical_anomaly_status if rec else "AWAITING_STEP",
                            "automation_status": rec.automation_status if rec else "IDLE",
                            "pre_protection_voltage_v": rec.pre_protection_voltage_v if rec else None,
                            "pre_protection_current_a": rec.pre_protection_current_a if rec else None,
                            "pre_protection_power_w": rec.pre_protection_power_w if rec else None,
                        }
                    )
                sensor = room.occupancy_sensor
                rooms_payload.append(
                    {
                        **asdict(s),
                        "manual_override": room.manual_override,
                        "stay_status": sensor.stay_status.value,
                        "synthetic_stay_ref": sensor.synthetic_stay_ref,
                        "physical_status": sensor.physical_status.value,
                        "rfid_card_status": sensor.rfid_card_status.value,
                        "door_status": sensor.door_status.value,
                        "presence_status": sensor.presence_status.value,
                        "operational_mode": sensor.operational_mode.value,
                        "occupancy_uncertainty_reason": sensor.occupancy_uncertainty_reason,
                        "appliances": apps_payload,
                    }
                )

            # Energy breakdowns
            type_kwh = {"AC": 0.0, "FAN": 0.0, "LIGHTING": 0.0}
            supply_kwh = {"AC": 0.0, "DC": 0.0}
            for room in rt.hotel.rooms.values():
                for app in room.appliances:
                    ekwh = rt.accumulator.get_appliance_energy_kwh(room.room_id, app.config.appliance_id)
                    t = app.config.appliance_type.value
                    st = app.config.supply_type.value
                    type_kwh[t] = round(type_kwh.get(t, 0.0) + ekwh, 6)
                    supply_kwh[st] = round(supply_kwh.get(st, 0.0) + ekwh, 6)

            # Occupied vs vacant energy from history
            occ_kwh = 0.0
            vac_kwh = 0.0
            for r in rt.history:
                if r.occupancy_state:
                    occ_kwh += r.interval_energy_kwh
                else:
                    vac_kwh += r.interval_energy_kwh

            power_series = [
                {
                    "timestamp": row["timestamp"].isoformat(),
                    "power_kw": round(row["hotel_power_w"] / 1000.0, 4),
                    "energy_kwh": row["hotel_interval_energy_kwh"],
                    "occupied_rooms": row["occupied_rooms"],
                }
                for row in list(rt.hotel_step_history)[-48:]
            ]
            peak_kw = max((p["power_kw"] for p in power_series), default=0.0)
            avg_kw = round(sum(p["power_kw"] for p in power_series) / len(power_series), 4) if power_series else 0.0

            # Recent per-appliance telemetry history (last 300 records for Page 3 charts)
            telemetry_history = [
                {
                    "timestamp": r.timestamp.isoformat(),
                    "room_id": r.room_id,
                    "appliance_id": r.appliance_id,
                    "supply_type": r.supply_type,
                    "voltage_v": r.voltage_v,
                    "current_a": r.current_a,
                    "real_power_w": r.real_power_w,
                    "pre_protection_voltage_v": r.pre_protection_voltage_v,
                    "pre_protection_current_a": r.pre_protection_current_a,
                    "pre_protection_power_w": r.pre_protection_power_w,
                    "anomaly_status": r.electrical_anomaly_status,
                    "automation_status": r.automation_status,
                }
                for r in list(rt.history)[-300:]
            ]

            alerts_payload = [
                {
                    "timestamp": a.timestamp.isoformat(),
                    "room_id": a.room_id,
                    "appliance_id": a.appliance_id,
                    "alert_type": a.alert_type.value,
                    "voltage_v": a.voltage_v,
                    "current_a": a.current_a,
                    "real_power_w": a.real_power_w,
                    "message": a.message,
                    "active": rt.controller.alert_manager.is_fault_active(
                        a.room_id, a.appliance_id, a.alert_type
                    ),
                }
                for a in rt.controller.alert_manager.alerts[-40:][::-1]
            ]

            events_payload = [
                {
                    "timestamp": e.timestamp.isoformat(),
                    "room_id": e.room_id,
                    "appliance_id": e.appliance_id,
                    "previous_state": e.previous_state,
                    "new_state": e.new_state,
                    "reason": e.reason,
                    "priority": e.priority,
                    "category": (
                        "DETERMINISTIC_PROTECTION" if e.priority == 1 else "RULE_BASED_OCCUPANCY"
                    ),
                }
                for e in rt.controller.events[-50:][::-1]
            ]

            recs_payload = [
                {
                    "timestamp": r.timestamp.isoformat(),
                    "room_id": r.room_id,
                    "appliance_id": r.appliance_id,
                    "source_type": r.source_type,
                    "reason": r.reason,
                    "supporting_data": r.supporting_data,
                    "suggested_action": r.suggested_action,
                    "restrictions": r.restrictions,
                }
                for r in rt.get_recommendations()[:20]
            ]

            savings_payload = None
            if self.last_savings is not None:
                savings_payload = {
                    "comparison": asdict(self.last_savings.comparison),
                    "automation_action_count": self.last_savings.automation_action_count,
                    "room_rows": self.last_savings.room_rows[:25],
                    "appliance_rows": sorted(
                        self.last_savings.appliance_rows,
                        key=lambda x: x["avoided_kwh"],
                        reverse=True,
                    )[:20],
                }

            ml_details = None
            if bundle is not None:
                ml_details = {
                    "model_name": bundle.selected_model_name,
                    "model_version": bundle.model_version,
                    "dataset_version": bundle.dataset_version,
                    "trained_total_rooms": bundle.trained_total_rooms,
                    "trained_interval_s": getattr(bundle, "trained_sampling_interval_seconds", 900),
                    "horizon_steps": getattr(bundle, "horizon_steps", 4),
                    "validation_metrics": [asdict(m) for m in bundle.validation_metrics],
                    "test_metrics": asdict(bundle.test_metrics),
                    "appliance_anomaly_metrics": (
                        asdict(bundle.appliance_anomaly_metrics)
                        if bundle.appliance_anomaly_metrics
                        else asdict(bundle.anomaly_metrics)
                    ),
                    "prediction_history": [
                        {
                            "timestamp": p["timestamp"].isoformat(),
                            "step": p["step"],
                            "predicted_next_1h_kwh": p["predicted_next_1h_kwh"],
                            "ml_anomaly": p["ml_anomaly"],
                        }
                        for p in list(rt.prediction_history)[-30:]
                    ],
                    "appliance_anomalies": [
                        {
                            **a,
                            "timestamp": (
                                a["timestamp"].isoformat()
                                if hasattr(a["timestamp"], "isoformat")
                                else str(a["timestamp"])
                            ),
                        }
                        for a in rt.last_appliance_anomalies
                    ],
                }

            return {
                "runtime": {
                    "status": rt.status.value,
                    "mode": rt.mode.value,
                    "sim_clock": rt.sim_clock.isoformat(),
                    "step_count": rt.step_count,
                    "complete_record_count": rt.complete_record_count,
                    "is_simulated": True,
                    "config": {
                        "hotel_name": rt.config.hotel_name,
                        "use_default_hotel": rt.config.use_default_hotel,
                        "num_guest_rooms": rt.config.num_guest_rooms,
                        "sampling_interval_seconds": rt.config.sampling_interval_seconds,
                        "simulation_speed": rt.config.simulation_speed,
                        "tariff_inr_per_kwh": rt.config.tariff_inr_per_kwh,
                        "enable_automation": rt.config.enable_automation,
                        "vacancy_delay_seconds": rt.config.vacancy_delay_seconds,
                        "recovery_delay_seconds": rt.config.recovery_delay_seconds,
                        "min_ac_restart_seconds": rt.config.min_ac_restart_seconds,
                    },
                },
                "overview": {
                    "total_power_kw": round(total_power_w / 1000.0, 4),
                    "ac_power_kw": round(ac_power_w / 1000.0, 4),
                    "dc_power_kw": round(dc_power_w / 1000.0, 4),
                    "peak_demand_kw": peak_kw,
                    "average_demand_kw": avg_kw,
                    "total_energy_kwh": rt.accumulator.get_total_energy_kwh(),
                    "estimated_cost_inr": rt.accumulator.get_total_cost_inr(),
                    "occupied_rooms": sum(1 for r in rt.hotel.rooms.values() if r.occupancy_sensor.is_occupied),
                    "vacant_rooms": sum(1 for r in rt.hotel.rooms.values() if not r.occupancy_sensor.is_occupied),
                    "total_rooms": rt.hotel.room_count,
                    "active_appliances": sum(1 for r in rt.hotel.rooms.values() for a in r.appliances if a.is_enabled),
                    "total_appliances": sum(len(r.appliances) for r in rt.hotel.rooms.values()),
                    "active_faults": len(rt.controller.alert_manager._active_faults),
                    "ml_anomalies_count": len(rt.last_appliance_anomalies),
                    "automation_actions_count": len([e for e in rt.controller.events if e.priority != 1]),
                    "next_1h_forecast_kwh": rt.last_predicted_next_1h_kwh,
                    "forecast_status": rt.last_prediction_status,
                    "forecast_compatible": is_compat,
                    "compatibility_message": compat_msg,
                    "model_name": bundle.selected_model_name if bundle else None,
                },
                "rooms": rooms_payload,
                "power_series": power_series,
                "telemetry_history": telemetry_history,
                "appliance_breakdown": [
                    {"category": k, "energy_kwh": v} for k, v in type_kwh.items()
                ],
                "analytics": {
                    "ac_kwh": supply_kwh["AC"],
                    "dc_kwh": supply_kwh["DC"],
                    "occupied_kwh": round(occ_kwh, 6),
                    "vacant_kwh": round(vac_kwh, 6),
                },
                "alerts": alerts_payload,
                "events": events_payload,
                "recommendations": recs_payload,
                "savings": savings_payload,
                "ml_details": ml_details,
                "predefined_scenarios": list(PREDEFINED_SCENARIOS),
            }
