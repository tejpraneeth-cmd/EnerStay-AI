"""Live inference adapter implementing EnergyPredictorProtocol with strict compatibility."""

from pathlib import Path
import numpy as np
import pandas as pd

from smart_hotel_energy.interfaces import EnergyPredictorProtocol

from .appliance_anomaly import build_appliance_anomaly_features
from .features import FORECAST_FEATURE_COLUMNS, HORIZON_STEPS_1H, WARMUP_STEPS, build_forecast_features
from .persistence import ModelBundle, load_model_bundle


class JoblibEnergyPredictor(EnergyPredictorProtocol):
    """Loads trusted local ModelBundle(s) and enforces strict compatibility checks."""

    def __init__(self, bundle: ModelBundle | None = None) -> None:
        self.bundle = bundle

    @classmethod
    def from_path(cls, path: str, target_total_rooms: int | None = None) -> "JoblibEnergyPredictor":
        """Load bundle from path, or auto-select size-matched bundle in same directory if available."""
        p = Path(path)
        if target_total_rooms is not None and p.parent.is_dir():
            guest_count = max(1, target_total_rooms - 2)
            sized_path = p.parent / f"hotel_ml_{guest_count}rooms.joblib"
            if sized_path.is_file():
                sized_bundle = load_model_bundle(sized_path)
                if sized_bundle is not None:
                    return cls(bundle=sized_bundle)
        return cls(bundle=load_model_bundle(p))

    @property
    def is_trained(self) -> bool:
        return self.bundle is not None

    def check_compatibility(
        self,
        total_rooms: int,
        sampling_interval_seconds: int,
        horizon_steps: int = HORIZON_STEPS_1H,
    ) -> tuple[bool, str]:
        """Enforce compatibility with hotel size, sampling interval, and horizon."""
        if self.bundle is None:
            return False, "No trained ML model loaded."
        if total_rooms != self.bundle.trained_total_rooms:
            return (
                False,
                f"Incompatible hotel size: model trained for {self.bundle.trained_total_rooms} rooms, "
                f"active simulator has {total_rooms} rooms.",
            )
        trained_interval = getattr(self.bundle, "trained_sampling_interval_seconds", 900)
        if sampling_interval_seconds != trained_interval:
            return (
                False,
                f"Incompatible sampling interval: model trained at {trained_interval}s, "
                f"active simulator is {sampling_interval_seconds}s.",
            )
        trained_horizon = getattr(self.bundle, "horizon_steps", HORIZON_STEPS_1H)
        if horizon_steps != trained_horizon:
            return (
                False,
                f"Incompatible forecast horizon: model trained for {trained_horizon} steps, "
                f"requested {horizon_steps} steps.",
            )
        if tuple(self.bundle.feature_columns) != FORECAST_FEATURE_COLUMNS:
            return (
                False,
                "Incompatible feature schema: loaded model features do not match runtime schema.",
            )
        return True, "Compatible"

    def predict_energy_kwh(self, historical_features: pd.DataFrame) -> pd.Series | None:
        if self.bundle is None or historical_features.empty:
            return None
        cols = list(self.bundle.feature_columns)
        if not all(c in historical_features.columns for c in cols):
            return None
        preds = np.clip(self.bundle.forecast_model.predict(historical_features[cols]), 0.0, None)
        return pd.Series(preds, index=historical_features.index, name="predicted_next_1h_kwh")

    def predict_latest_from_hotel_history(
        self,
        hotel_history_df: pd.DataFrame,
        total_rooms: int | None = None,
        sampling_interval_seconds: int = 900,
    ) -> tuple[float | None, bool, str]:
        """Build lagged features from hotel history and predict next-1h kWh if compatible."""
        if self.bundle is None:
            return None, False, "No trained ML model loaded."

        if total_rooms is not None:
            ok, reason = self.check_compatibility(total_rooms, sampling_interval_seconds)
            if not ok:
                return None, False, reason

        if len(hotel_history_df) < WARMUP_STEPS + 1:
            return (
                None,
                False,
                f"Warm-up: need {WARMUP_STEPS + 1} intervals (have {len(hotel_history_df)}).",
            )
        feat_df = build_forecast_features(hotel_history_df, include_target=False)
        if feat_df.empty:
            return None, False, "Insufficient valid lagged history for prediction."

        latest_row = feat_df.iloc[[-1]]
        pred_series = self.predict_energy_kwh(latest_row[list(FORECAST_FEATURE_COLUMNS)])
        if pred_series is None:
            return None, False, "Feature mismatch with loaded model bundle."

        pred_kwh = round(float(pred_series.iloc[0]), 4)
        is_anom = bool(self.bundle.anomaly_model.predict_is_anomaly(latest_row)[0])
        return pred_kwh, is_anom, "OK"

    def detect_appliance_anomalies(self, history_df: pd.DataFrame) -> list[dict]:
        """Run the appliance-level anomaly detector on recent simulation history."""
        if self.bundle is None or self.bundle.appliance_anomaly_model is None or history_df.empty:
            return []
        feat = build_appliance_anomaly_features(history_df)
        if feat.empty:
            return []
        latest_ts = feat["timestamp"].max()
        latest_feat = feat[feat["timestamp"] == latest_ts].copy().reset_index(drop=True)
        preds = self.bundle.appliance_anomaly_model.predict(latest_feat)
        flagged = latest_feat[preds]
        return [
            {
                "timestamp": row["timestamp"],
                "room_id": row["room_id"],
                "appliance_id": row["appliance_id"],
                "appliance_type": row["appliance_type"],
                "power_w": round(float(row["real_power_w"]), 2),
                "normalized_residual": round(float(row["normalized_residual"]), 3),
            }
            for _, row in flagged.iterrows()
        ]
