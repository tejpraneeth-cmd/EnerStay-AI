"""Stateful live simulation runtime connecting hotel, occupancy, energy, automation, and ML."""

import random
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum

import pandas as pd

from .automation import AutomationConfig, AutomationController
from .energy import EnergyAccumulator
from .hotel import Hotel, create_default_hotel, create_scalable_hotel
from .ml.predictor import JoblibEnergyPredictor
from .ml.recommendations import EnergyRecommendation, generate_recommendations
from .ml.storage import ChunkedDatasetWriter
from .ml.trainer import DEFAULT_MODEL_PATH
from .models import ApplianceType, ScenarioType
from .occupancy import (
    DoorStatus,
    OperationalMode,
    PresenceSensorStatus,
    RfidCardStatus,
    StayStatus,
)
from .simulator import SCENARIO_FACTORS
from .tariff import TariffConfig
from .timeseries import TimeSeriesRecord, evaluate_and_record_appliance

PREDEFINED_SCENARIOS: tuple[str, ...] = (
    "1. Normal hotel operation",
    "2. Vacant room with unnecessary appliances running",
    "3. AC overvoltage",
    "4. AC undervoltage",
    "5. Appliance overcurrent",
    "6. Unusual appliance energy consumption",
    "7. Hotel peak-demand period",
    "8. Essential equipment protection",
    "9. Multiple simultaneous room events",
    "10. Recovery after electrical faults",
)


class RuntimeStatus(str, Enum):
    """Lifecycle states of the simulation runtime."""

    IDLE = "IDLE"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"


class SimulationMode(str, Enum):
    """Supported simulation execution modes."""

    LIVE = "LIVE"
    ACCELERATED = "ACCELERATED"
    MANUAL_SCENARIO = "MANUAL_SCENARIO"
    HISTORICAL_REPLAY = "HISTORICAL_REPLAY"


@dataclass
class RuntimeConfig:
    """Validated configuration for the interactive simulation runtime."""

    hotel_name: str = "Smart Eco Hotel"
    use_default_hotel: bool = True
    num_guest_rooms: int = 3
    sampling_interval_seconds: int = 60
    simulation_speed: float = 1.0
    seed: int = 42
    tariff_inr_per_kwh: float = 9.0
    vacancy_delay_seconds: int = 300
    recovery_delay_seconds: int = 120
    min_ac_restart_seconds: int = 180
    enable_automation: bool = True
    variation_pct: float = 0.01
    max_history_records: int = 5000
    model_path: str = str(DEFAULT_MODEL_PATH)
    complete_history_csv: str | None = None

    def __post_init__(self) -> None:
        if not self.hotel_name.strip():
            raise ValueError("hotel_name must be non-empty.")
        if self.num_guest_rooms <= 0 or self.num_guest_rooms > 200:
            raise ValueError("num_guest_rooms must be between 1 and 200.")
        if self.sampling_interval_seconds <= 0 or self.sampling_interval_seconds > 3600:
            raise ValueError("sampling_interval_seconds must be between 1 and 3600.")
        if self.simulation_speed <= 0 or self.simulation_speed > 60:
            raise ValueError("simulation_speed must be between 0.1 and 60.")
        if self.tariff_inr_per_kwh < 0:
            raise ValueError("tariff_inr_per_kwh cannot be negative.")
        if self.vacancy_delay_seconds < 0:
            raise ValueError("vacancy_delay_seconds cannot be negative.")
        if self.recovery_delay_seconds < 0:
            raise ValueError("recovery_delay_seconds cannot be negative.")
        if self.min_ac_restart_seconds < 0:
            raise ValueError("min_ac_restart_seconds cannot be negative.")
        if not (0.0 <= self.variation_pct <= 0.05):
            raise ValueError("variation_pct must be between 0.0 and 0.05.")
        if self.max_history_records < 100:
            raise ValueError("max_history_records must be at least 100.")


@dataclass
class ActiveFaultInjection:
    """Active fault injection with explicit scope and remaining step duration."""

    room_id: str
    appliance_id: str | None
    label: str
    voltage_multiplier: float
    current_multiplier: float
    remaining_steps: int


@dataclass(frozen=True)
class ManualControlRecord:
    """Audit record for a user's manual ON/OFF request."""

    timestamp: datetime
    room_id: str
    appliance_id: str
    requested_state: bool
    accepted: bool
    reason: str
    is_simulated: bool = True


@dataclass(frozen=True)
class RoomSummary:
    """Room-level aggregated telemetry, faults, anomalies, and wastage indicators."""

    room_id: str
    room_name: str
    room_type: str
    is_occupied: bool
    current_power_w: float
    interval_energy_kwh: float
    cumulative_energy_kwh: float
    estimated_cost_inr: float
    active_appliances: int
    total_appliances: int
    electrical_fault_count: int
    ml_anomaly_count: int
    wastage_flag: bool


class SimulationRuntime:
    """Stateful simulation engine safe across Streamlit reruns."""

    def __init__(self, config: RuntimeConfig | None = None) -> None:
        self.config = config or RuntimeConfig()
        self.start_time = datetime(2026, 1, 1, 8, 0, 0)
        self._init_state()

    def _build_hotel(self) -> Hotel:
        if self.config.use_default_hotel:
            return create_default_hotel(
                name=self.config.hotel_name,
                vacancy_delay_seconds=self.config.vacancy_delay_seconds,
            )
        return create_scalable_hotel(
            num_guest_rooms=self.config.num_guest_rooms,
            include_conference=True,
            include_reception=True,
            vacancy_delay_seconds=self.config.vacancy_delay_seconds,
            name=self.config.hotel_name,
        )

    def _init_state(self) -> None:
        self.status = RuntimeStatus.IDLE
        self.mode = SimulationMode.LIVE
        self.sim_clock = self.start_time
        self.step_count = 0
        self._last_processed_step = -1
        self._rng = random.Random(self.config.seed)
        self.hotel = self._build_hotel()
        self.tariff = TariffConfig(rate_inr_per_kwh=self.config.tariff_inr_per_kwh)
        self.accumulator = EnergyAccumulator(tariff=self.tariff)
        self.controller = AutomationController(
            config=AutomationConfig(
                recovery_delay_seconds=self.config.recovery_delay_seconds,
                min_ac_restart_seconds=self.config.min_ac_restart_seconds,
                re_enable_on_occupied=True,
                enable_routine_energy_saving=self.config.enable_automation,
            )
        )
        self.history: deque[TimeSeriesRecord] = deque(maxlen=self.config.max_history_records)
        self.hotel_step_history: deque[dict] = deque(maxlen=2000)
        self.complete_record_count: int = 0
        self._complete_writer = (
            ChunkedDatasetWriter(self.config.complete_history_csv)
            if self.config.complete_history_csv
            else None
        )
        self.manual_requests: list[ManualControlRecord] = []
        self.active_injections: list[ActiveFaultInjection] = []
        self.replay_df: pd.DataFrame | None = None
        self.replay_index: int = 0

        self.predictor = JoblibEnergyPredictor.from_path(
            self.config.model_path, target_total_rooms=self.hotel.room_count
        )
        self._last_predicted_step: int = -1
        self.last_predicted_next_1h_kwh: float | None = None
        self.last_ml_anomaly: bool = False
        self.last_appliance_anomalies: list[dict] = []
        self.last_prediction_status: str = (
            "Warm-up: waiting for simulation history."
            if self.predictor.is_trained
            else "No trained ML model loaded."
        )
        self.prediction_history: deque[dict] = deque(maxlen=500)

    def reload_predictor(self, model_path: str | None = None) -> bool:
        path = model_path or self.config.model_path
        self.config.model_path = path
        self.predictor = JoblibEnergyPredictor.from_path(
            path, target_total_rooms=self.hotel.room_count
        )
        self._last_predicted_step = -1
        self._update_ml_prediction()
        return self.predictor.is_trained

    def _update_ml_prediction(self) -> None:
        if self._last_predicted_step == self.step_count:
            return
        self._last_predicted_step = self.step_count
        hotel_df = self.get_hotel_level_history_df()
        pred_kwh, is_anom, msg = self.predictor.predict_latest_from_hotel_history(
            hotel_df,
            total_rooms=self.hotel.room_count,
            sampling_interval_seconds=self.config.sampling_interval_seconds,
        )
        self.last_predicted_next_1h_kwh = pred_kwh
        self.last_ml_anomaly = is_anom
        self.last_prediction_status = msg
        self.last_appliance_anomalies = self.predictor.detect_appliance_anomalies(
            self.get_history_df()
        )
        if pred_kwh is not None:
            self.prediction_history.append(
                {
                    "timestamp": self.sim_clock,
                    "step": self.step_count,
                    "predicted_next_1h_kwh": pred_kwh,
                    "ml_anomaly": is_anom,
                }
            )

    def start(self) -> None:
        self.status = RuntimeStatus.RUNNING

    def pause(self) -> None:
        if self.status == RuntimeStatus.RUNNING:
            self.status = RuntimeStatus.PAUSED

    def resume(self) -> None:
        if self.status == RuntimeStatus.PAUSED:
            self.status = RuntimeStatus.RUNNING

    def stop(self) -> None:
        self.status = RuntimeStatus.STOPPED

    def reset(self, new_config: RuntimeConfig | None = None) -> None:
        if new_config is not None:
            self.config = new_config
        self._init_state()

    def tick_if_running(self) -> list[TimeSeriesRecord]:
        if self.status != RuntimeStatus.RUNNING:
            return []
        steps = max(1, int(round(self.config.simulation_speed)))
        out: list[TimeSeriesRecord] = []
        for _ in range(steps):
            out.extend(self.step_once())
        return out

    def step_once(self, run_ml: bool = True) -> list[TimeSeriesRecord]:
        target_step = self.step_count
        if target_step <= self._last_processed_step:
            return []

        ts = self.start_time + timedelta(
            seconds=target_step * self.config.sampling_interval_seconds
        )
        self.sim_clock = ts
        step_records: list[TimeSeriesRecord] = []

        if self.mode in (SimulationMode.LIVE, SimulationMode.ACCELERATED) and target_step > 0:
            for room in self.hotel.rooms.values():
                if self._rng.random() < 0.08:
                    room.occupancy_sensor.set_occupied(
                        not room.occupancy_sensor.is_occupied,
                        ts,
                        reason="simulated_occupancy_schedule",
                    )

        step_power_w = 0.0
        step_energy_kwh = 0.0
        occ_rooms = 0
        active_apps = 0
        active_ac = 0
        faults = 0

        for room in self.hotel.rooms.values():
            if room.occupancy_sensor.is_occupied:
                occ_rooms += 1
            for appliance in room.appliances:
                aid = appliance.config.appliance_id
                v_mult = 1.0 + (
                    self._rng.uniform(-self.config.variation_pct, self.config.variation_pct)
                    if self.config.variation_pct > 0
                    else 0.0
                )
                i_mult = 1.0 + (
                    self._rng.uniform(-self.config.variation_pct, self.config.variation_pct)
                    if self.config.variation_pct > 0
                    else 0.0
                )

                for inj in self.active_injections:
                    if inj.remaining_steps > 0 and inj.room_id == room.room_id:
                        if inj.appliance_id is None or inj.appliance_id == aid:
                            v_mult = inj.voltage_multiplier
                            i_mult = inj.current_multiplier

                rec = evaluate_and_record_appliance(
                    timestamp=ts,
                    room=room,
                    appliance=appliance,
                    v_mult=v_mult,
                    i_mult=i_mult,
                    accumulator=self.accumulator,
                    tariff=self.tariff,
                    controller=self.controller,
                )
                self.history.append(rec)
                step_records.append(rec)
                self.complete_record_count += 1

                step_power_w += rec.real_power_w
                step_energy_kwh += rec.interval_energy_kwh
                if rec.appliance_state:
                    active_apps += 1
                    if appliance.config.appliance_type == ApplianceType.AC:
                        active_ac += 1
                if rec.electrical_anomaly_status != "NORMAL":
                    faults += 1

        if self._complete_writer is not None and step_records:
            self._complete_writer.write_chunk(pd.DataFrame([asdict(r) for r in step_records]))

        self.hotel_step_history.append(
            {
                "timestamp": ts,
                "hour": ts.hour,
                "day_of_week": ts.weekday(),
                "is_weekend": int(ts.weekday() >= 5),
                "occupied_rooms": occ_rooms,
                "total_rooms": self.hotel.room_count,
                "occupancy_rate": round(occ_rooms / self.hotel.room_count, 4),
                "active_appliances": active_apps,
                "active_ac_count": active_ac,
                "synthetic_outdoor_temp_c": 28.0,
                "hotel_power_w": round(step_power_w, 4),
                "hotel_interval_energy_kwh": round(step_energy_kwh, 6),
                "fault_count": faults,
            }
        )

        remaining: list[ActiveFaultInjection] = []
        for inj in self.active_injections:
            inj.remaining_steps -= 1
            if inj.remaining_steps > 0:
                remaining.append(inj)
        self.active_injections = remaining

        self._last_processed_step = target_step
        self.step_count += 1

        if run_ml:
            self._update_ml_prediction()

        return step_records

    def run_accelerated(self, duration_hours: float) -> int:
        if duration_hours <= 0:
            raise ValueError("duration_hours must be positive.")
        prev_mode = self.mode
        self.mode = SimulationMode.ACCELERATED
        total_steps = max(
            1, int(round((duration_hours * 3600.0) / self.config.sampling_interval_seconds))
        )
        for i in range(total_steps):
            self.step_once(run_ml=(i == total_steps - 1))
        self.mode = prev_mode
        return total_steps

    def preload_warmup_history(self, steps: int = 20) -> int:
        for i in range(steps):
            self.step_once(run_ml=(i == steps - 1))
        return steps

    def set_room_occupancy(self, room_id: str, occupied: bool) -> None:
        room = self.hotel.rooms[room_id]
        room.occupancy_sensor.set_occupied(occupied, self.sim_clock, reason="manual_ui_control")

    def set_room_operational_signals(
        self,
        room_id: str,
        stay_status: StayStatus | None = None,
        rfid_card_status: RfidCardStatus | None = None,
        door_status: DoorStatus | None = None,
        presence_status: PresenceSensorStatus | None = None,
        operational_mode: OperationalMode | None = None,
    ) -> None:
        sensor = self.hotel.rooms[room_id].occupancy_sensor
        if stay_status is not None:
            if stay_status == StayStatus.CHECKED_IN:
                sensor.check_in(self.sim_clock, reason="manual_ui_checkin")
            else:
                sensor.check_out(self.sim_clock, reason="manual_ui_checkout")
        if rfid_card_status is not None:
            sensor.set_rfid_card(rfid_card_status, self.sim_clock, reason="manual_ui_rfid")
        if door_status is not None:
            sensor.set_door(door_status, self.sim_clock, reason="manual_ui_door")
        if presence_status is not None:
            sensor.set_presence(presence_status, self.sim_clock, reason="manual_ui_presence")
        if operational_mode is not None:
            sensor.set_operational_mode(operational_mode, self.sim_clock, reason="manual_ui_mode")

    def set_room_manual_override(self, room_id: str, override: bool) -> None:
        self.hotel.rooms[room_id].manual_override = override

    def request_appliance_state(
        self, room_id: str, appliance_id: str, turn_on: bool
    ) -> tuple[bool, str]:
        room = self.hotel.rooms[room_id]
        appliance = room.get_appliance(appliance_id)

        if turn_on:
            can_start, reason = self.controller.can_restart(
                self.sim_clock, room_id, appliance
            )
            if not can_start:
                self.manual_requests.append(
                    ManualControlRecord(
                        timestamp=self.sim_clock,
                        room_id=room_id,
                        appliance_id=appliance_id,
                        requested_state=True,
                        accepted=False,
                        reason=reason,
                    )
                )
                return False, reason
            appliance.turn_on()
            msg = "Manual ON request accepted."
        else:
            appliance.turn_off()
            msg = "Manual OFF request accepted."

        self.manual_requests.append(
            ManualControlRecord(
                timestamp=self.sim_clock,
                room_id=room_id,
                appliance_id=appliance_id,
                requested_state=turn_on,
                accepted=True,
                reason=msg,
            )
        )
        return True, msg

    def inject_fault(
        self,
        room_id: str,
        appliance_id: str | None,
        scenario: ScenarioType | str,
        duration_steps: int = 3,
        voltage_multiplier: float | None = None,
        current_multiplier: float | None = None,
    ) -> None:
        if duration_steps <= 0:
            raise ValueError("duration_steps must be positive.")

        if isinstance(scenario, ScenarioType):
            v_m, i_m = SCENARIO_FACTORS[scenario]
            label = scenario.value
        elif scenario == "EXCESSIVE_POWER":
            v_m, i_m = (1.0, 1.22)
            label = "EXCESSIVE_POWER"
        elif scenario == "COMBINED_FAULT":
            v_m, i_m = (1.18, 1.40)
            label = "COMBINED_FAULT"
        else:
            v_m, i_m = (1.0, 1.0)
            label = str(scenario)

        self.active_injections.append(
            ActiveFaultInjection(
                room_id=room_id,
                appliance_id=appliance_id,
                label=label,
                voltage_multiplier=v_m if voltage_multiplier is None else voltage_multiplier,
                current_multiplier=i_m if current_multiplier is None else current_multiplier,
                remaining_steps=duration_steps,
            )
        )

    def apply_predefined_scenario(self, scenario_label: str) -> str:
        """Apply one of the 10 predefined demonstration scenarios through the real engine."""
        room_ids = list(self.hotel.rooms.keys())
        r0 = room_ids[0]
        r1 = room_ids[1] if len(room_ids) > 1 else r0

        if scenario_label.startswith("1."):
            self.active_injections.clear()
            for r in self.hotel.rooms.values():
                for a in r.appliances:
                    a.turn_on()
            self.step_once()
            return "Simulated normal hotel operation."
        if scenario_label.startswith("2."):
            self.set_room_occupancy(r1, False)
            for a in self.hotel.rooms[r1].appliances:
                a.turn_on()
            self.step_once()
            return f"Set {r1} vacant with appliances running."
        if scenario_label.startswith("3."):
            self.inject_fault(r0, f"{r0}_ac_1", ScenarioType.OVERVOLTAGE, duration_steps=2)
            self.step_once()
            return f"Injected AC overvoltage on {r0}_ac_1."
        if scenario_label.startswith("4."):
            self.inject_fault(r0, f"{r0}_ac_1", ScenarioType.UNDERVOLTAGE, duration_steps=2)
            self.step_once()
            return f"Injected AC undervoltage on {r0}_ac_1."
        if scenario_label.startswith("5."):
            self.inject_fault(r0, f"{r0}_fan_1", ScenarioType.OVERCURRENT, duration_steps=2)
            self.step_once()
            return f"Injected overcurrent on {r0}_fan_1."
        if scenario_label.startswith("6."):
            self.inject_fault(r0, f"{r0}_ac_1", "EXCESSIVE_POWER", duration_steps=2)
            self.step_once()
            return f"Injected unusual high consumption on {r0}_ac_1."
        if scenario_label.startswith("7."):
            for r in self.hotel.rooms.values():
                self.set_room_occupancy(r.room_id, True)
                for a in r.appliances:
                    a.turn_on()
            self.step_once()
            return "Simulated hotel peak-demand period (all rooms occupied)."
        if scenario_label.startswith("8."):
            self.set_room_occupancy(r0, False)
            self.hotel.rooms[r0].occupancy_sensor.unoccupied_since = (
                self.sim_clock - timedelta(seconds=self.config.vacancy_delay_seconds + 60)
            )
            self.step_once()
            return f"Verified essential lighting protection during {r0} vacancy shutoff."
        if scenario_label.startswith("9."):
            self.inject_fault(r0, f"{r0}_ac_1", ScenarioType.OVERVOLTAGE, duration_steps=2)
            self.inject_fault(r1, f"{r1}_fan_1", ScenarioType.OVERCURRENT, duration_steps=2)
            self.step_once()
            return f"Injected simultaneous faults in {r0} and {r1}."

        # 10. Recovery after electrical faults
        self.active_injections.clear()
        self.step_once()
        return "Cleared fault injections and stepped simulation for recovery."

    def load_replay_dataset(self, df: pd.DataFrame) -> None:
        self.replay_df = df.copy()
        self.replay_index = 0
        self.mode = SimulationMode.HISTORICAL_REPLAY

    def get_history_df(self) -> pd.DataFrame:
        if not self.history:
            return pd.DataFrame()
        return pd.DataFrame([asdict(r) for r in self.history])

    def get_hotel_level_history_df(self) -> pd.DataFrame:
        if not self.hotel_step_history:
            return pd.DataFrame()
        return pd.DataFrame(list(self.hotel_step_history))

    def get_latest_records(self) -> list[TimeSeriesRecord]:
        if not self.history:
            return []
        latest_ts = self.history[-1].timestamp
        return [r for r in self.history if r.timestamp == latest_ts]

    def get_room_summaries(self) -> list[RoomSummary]:
        """Aggregate per-room electrical load, energy, cost, faults, anomalies, and wastage."""
        latest_by_app = {r.appliance_id: r for r in self.get_latest_records()}
        anom_rooms = {a["room_id"] for a in self.last_appliance_anomalies}
        summaries: list[RoomSummary] = []

        for room in self.hotel.rooms.values():
            rid = room.room_id
            recs = [latest_by_app[a.config.appliance_id] for a in room.appliances if a.config.appliance_id in latest_by_app]
            curr_w = round(sum(r.real_power_w for r in recs), 2)
            int_kwh = round(sum(r.interval_energy_kwh for r in recs), 6)
            cum_kwh = self.accumulator.get_room_energy_kwh(rid)
            cost_inr = round(cum_kwh * self.tariff.rate_inr_per_kwh, 4)
            active_apps = sum(1 for a in room.appliances if a.is_enabled)
            fault_cnt = sum(1 for f in self.controller.alert_manager._active_faults if f[0] == rid)
            ml_cnt = sum(1 for a in self.last_appliance_anomalies if a["room_id"] == rid)
            wastage = (not room.occupancy_sensor.is_occupied) and any(
                a.is_enabled and not a.config.is_essential for a in room.appliances
            )
            summaries.append(
                RoomSummary(
                    room_id=rid,
                    room_name=room.name,
                    room_type=room.room_type.value,
                    is_occupied=room.occupancy_sensor.is_occupied,
                    current_power_w=curr_w,
                    interval_energy_kwh=int_kwh,
                    cumulative_energy_kwh=cum_kwh,
                    estimated_cost_inr=cost_inr,
                    active_appliances=active_apps,
                    total_appliances=len(room.appliances),
                    electrical_fault_count=fault_cnt,
                    ml_anomaly_count=ml_cnt or (1 if rid in anom_rooms else 0),
                    wastage_flag=wastage,
                )
            )
        return summaries

    def get_recommendations(self) -> list[EnergyRecommendation]:
        latest = self.get_latest_records()
        curr_power = sum(r.real_power_w for r in latest)
        return generate_recommendations(
            timestamp=self.sim_clock,
            hotel=self.hotel,
            predicted_next_1h_kwh=self.last_predicted_next_1h_kwh,
            ml_anomaly_detected=self.last_ml_anomaly,
            current_hotel_power_w=curr_power,
            appliance_anomalies=self.last_appliance_anomalies,
            active_alerts=[
                a
                for a in self.controller.alert_manager.alerts
                if self.controller.alert_manager.is_fault_active(a.room_id, a.appliance_id, a.alert_type)
            ],
        )
