"""Intelligent energy-saving recommendation engine with deduplication."""

from dataclasses import dataclass
from datetime import datetime

from smart_hotel_energy.events import ElectricalAlert
from smart_hotel_energy.hotel import Hotel


@dataclass(frozen=True)
class EnergyRecommendation:
    """Structured recommendation distinguishing ML, deterministic, and rule-based sources."""

    timestamp: datetime
    room_id: str
    appliance_id: str
    source_type: str  # "ML_FORECAST", "ML_ANOMALY", "DETERMINISTIC_ALERT", "RULE_BASED"
    reason: str
    supporting_data: str
    suggested_action: str
    estimated_impact: str
    restrictions: str
    status: str = "OPEN"

    @property
    def target_id(self) -> str:
        return f"{self.room_id}/{self.appliance_id}" if self.appliance_id != "-" else self.room_id


def deduplicate_recommendations(
    recs: list[EnergyRecommendation],
) -> list[EnergyRecommendation]:
    """Remove duplicate recommendations sharing (room_id, appliance_id, source_type, reason)."""
    seen: set[tuple[str, str, str, str]] = set()
    unique: list[EnergyRecommendation] = []
    for rec in recs:
        key = (rec.room_id, rec.appliance_id, rec.source_type, rec.reason)
        if key not in seen:
            seen.add(key)
            unique.append(rec)
    return unique


def generate_recommendations(
    timestamp: datetime,
    hotel: Hotel,
    predicted_next_1h_kwh: float | None,
    ml_anomaly_detected: bool,
    current_hotel_power_w: float,
    appliance_anomalies: list[dict] | None = None,
    active_alerts: list[ElectricalAlert] | None = None,
    high_load_threshold_kw: float = 15.0,
) -> list[EnergyRecommendation]:
    """Generate deduplicated recommendations from ML outputs, alerts, and room state."""
    recs: list[EnergyRecommendation] = []

    if predicted_next_1h_kwh is not None and predicted_next_1h_kwh >= high_load_threshold_kw:
        recs.append(
            EnergyRecommendation(
                timestamp=timestamp,
                room_id="HOTEL_WIDE",
                appliance_id="-",
                source_type="ML_FORECAST",
                reason="Predicted next-hour hotel energy exceeds peak threshold.",
                supporting_data=f"Forecast={predicted_next_1h_kwh:.2f} kWh (threshold={high_load_threshold_kw:.1f} kWh)",
                suggested_action="Review avoidable nonessential loads in vacant zones prior to peak hour.",
                estimated_impact="Depends on vacant nonessential load reduction (not auto-switched).",
                restrictions="Never auto-disconnect occupied-room AC or essential equipment.",
            )
        )

    for anom in appliance_anomalies or []:
        recs.append(
            EnergyRecommendation(
                timestamp=timestamp,
                room_id=str(anom["room_id"]),
                appliance_id=str(anom["appliance_id"]),
                source_type="ML_ANOMALY",
                reason="Appliance-level detector flagged unusual contextual power consumption.",
                supporting_data=(
                    f"Type={anom['appliance_type']}, Power={anom['power_w']}W, "
                    f"NormResidual={anom['normalized_residual']:+.3f}"
                ),
                suggested_action="Inspect appliance for mechanical drag, blocked airflow, or abnormal standby.",
                estimated_impact="Diagnostic alert; requires facility inspection.",
                restrictions="Deterministic electrical fault protection remains independent.",
            )
        )

    if ml_anomaly_detected and not appliance_anomalies:
        recs.append(
            EnergyRecommendation(
                timestamp=timestamp,
                room_id="HOTEL_WIDE",
                appliance_id="-",
                source_type="ML_ANOMALY",
                reason="Hotel-level Isolation Forest flagged unusual contextual consumption pattern.",
                supporting_data=f"Current hotel power={current_hotel_power_w:.1f} W",
                suggested_action="Investigate unusual AC or heavy appliance consumption in active rooms.",
                estimated_impact="Diagnostic alert; requires facility review.",
                restrictions="Deterministic electrical fault protection remains independent.",
            )
        )

    for alert in active_alerts or []:
        recs.append(
            EnergyRecommendation(
                timestamp=alert.timestamp,
                room_id=alert.room_id,
                appliance_id=alert.appliance_id,
                source_type="DETERMINISTIC_ALERT",
                reason=f"Deterministic {alert.alert_type.value} condition detected.",
                supporting_data=f"V={alert.voltage_v:.2f}V, I={alert.current_a:.2f}A, P={alert.real_power_w:.2f}W",
                suggested_action="Verify supply voltage/load before clearing protective interlock.",
                estimated_impact="Safety-first protective action; not an efficiency saving.",
                restrictions="Protective interlock cannot be bypassed by manual override or ML.",
            )
        )

    for room in hotel.rooms.values():
        if not room.occupancy_sensor.is_occupied:
            for app in room.appliances:
                if app.is_enabled and not app.config.is_essential:
                    recs.append(
                        EnergyRecommendation(
                            timestamp=timestamp,
                            room_id=room.room_id,
                            appliance_id=app.config.appliance_id,
                            source_type="RULE_BASED",
                            reason="Unoccupied room has active nonessential appliance.",
                            supporting_data=f"Appliance={app.config.name}, Rated={app.config.rated_voltage_v}V",
                            suggested_action="Enable automatic occupancy saving or turn off vacant nonessential load.",
                            estimated_impact="Avoids idle consumption during vacancy.",
                            restrictions="Respects manual override and essential equipment protection.",
                        )
                    )

    return deduplicate_recommendations(recs)
