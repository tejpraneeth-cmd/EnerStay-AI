"""Appliance-level consumption anomaly detection and evaluation.

Distinguishes intelligent consumption anomalies (high/low consumption, abnormal
standby, gradual drift) from deterministic electrical faults (OV/UV/OC) and
routine energy wastage (vacant-room nonessential loads).
"""

import math
import random
from dataclasses import dataclass
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import Ridge
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

APPLIANCE_ANOMALY_FEATURES: tuple[str, ...] = (
    "normalized_power",
    "normalized_rolling_mean",
    "normalized_rolling_std",
    "normalized_residual",
    "is_operating",
    "occupancy_state",
    "cooling_demand",
    "hour_sin",
    "hour_cos",
)

RATED_POWER_DEFAULTS_W: dict[str, float] = {
    "AC": 230.0 * 6.5 * 0.85,      # 1270.75 W
    "FAN": 230.0 * 0.35 * 0.90,    # 72.45 W
    "LIGHTING": 12.0 * 2.0 * 1.0,  # 24.0 W
}


@dataclass(frozen=True)
class ApplianceAnomalyMetrics:
    """Comprehensive evaluation metrics for appliance-level anomaly detection."""

    detector_name: str
    precision: float
    recall: float
    f1_score: float
    tp: int
    fp: int
    tn: int
    fn: int
    false_positive_rate: float
    false_negative_rate: float
    mean_detection_delay_steps: float


def build_appliance_anomaly_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build non-leaky contextual features per appliance (no fault/automation labels)."""
    if df.empty:
        return pd.DataFrame()

    work = df.copy()
    work["timestamp"] = pd.to_datetime(work["timestamp"])
    work = work.sort_values(["appliance_id", "timestamp"]).reset_index(drop=True)

    rated_w = work["appliance_type"].map(RATED_POWER_DEFAULTS_W).fillna(100.0)
    power_col = "pre_protection_power_w" if "pre_protection_power_w" in work.columns else "real_power_w"
    power_w = work[power_col].astype(float)

    work["rated_power_w"] = rated_w
    work["normalized_power"] = power_w / rated_w

    grp = work.groupby("appliance_id")["normalized_power"]
    roll_mean = grp.transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean())
    roll_std = grp.transform(lambda s: s.shift(1).rolling(8, min_periods=2).std()).fillna(0.03)

    # First step per appliance has NaN rolling mean; fallback to expected operating ratio
    is_op = work["appliance_state"].astype(float)
    fallback_mean = np.where(is_op > 0.5, 0.95, 0.0)
    work["normalized_rolling_mean"] = roll_mean.fillna(pd.Series(fallback_mean, index=work.index))
    work["normalized_rolling_std"] = roll_std.clip(lower=0.01)

    cool = work["synthetic_cooling_demand"].astype(float) if "synthetic_cooling_demand" in work.columns else 1.0
    expected_norm = np.where(
        is_op > 0.5,
        np.where(work["appliance_type"] == "AC", cool, 1.0),
        0.0,
    )
    work["expected_normalized_power"] = expected_norm
    work["normalized_residual"] = work["normalized_power"] - expected_norm
    work["is_operating"] = is_op
    work["occupancy_state"] = work["occupancy_state"].astype(float)
    work["cooling_demand"] = cool

    hours = work["timestamp"].dt.hour.astype(float)
    work["hour_sin"] = np.sin(2.0 * math.pi * hours / 24.0)
    work["hour_cos"] = np.cos(2.0 * math.pi * hours / 24.0)
    return work


class ContextualZScoreDetector:
    """Per-category z-score detector on contextual power residuals."""

    def __init__(self, z_threshold: float = 3.0) -> None:
        self.z_threshold = z_threshold
        self._stats: dict[str, tuple[float, float]] = {}

    def fit(self, normal_feat_df: pd.DataFrame) -> "ContextualZScoreDetector":
        for app_type, sub in normal_feat_df.groupby("appliance_type"):
            res = sub["normalized_residual"].to_numpy(dtype=float)
            mu = float(np.mean(res))
            sigma = max(float(np.std(res)), 0.02)
            self._stats[str(app_type)] = (mu, sigma)
        return self

    def score(self, feat_df: pd.DataFrame) -> np.ndarray:
        scores = np.zeros(len(feat_df), dtype=float)
        for app_type, idx in feat_df.groupby("appliance_type").groups.items():
            mu, sigma = self._stats.get(str(app_type), (0.0, 0.05))
            res = feat_df.loc[idx, "normalized_residual"].to_numpy(dtype=float)
            scores[idx] = np.abs(res - mu) / sigma
        return scores

    def predict(self, feat_df: pd.DataFrame) -> np.ndarray:
        return self.score(feat_df) > self.z_threshold


class MADResidualDetector:
    """Per-category Median Absolute Deviation (MAD) detector on contextual residuals."""

    def __init__(self, mad_threshold: float = 3.5) -> None:
        self.mad_threshold = mad_threshold
        self._stats: dict[str, tuple[float, float]] = {}

    def fit(self, normal_feat_df: pd.DataFrame) -> "MADResidualDetector":
        for app_type, sub in normal_feat_df.groupby("appliance_type"):
            res = sub["normalized_residual"].to_numpy(dtype=float)
            med = float(np.median(res))
            mad = max(float(np.median(np.abs(res - med))) * 1.4826, 0.02)
            self._stats[str(app_type)] = (med, mad)
        return self

    def score(self, feat_df: pd.DataFrame) -> np.ndarray:
        scores = np.zeros(len(feat_df), dtype=float)
        for app_type, idx in feat_df.groupby("appliance_type").groups.items():
            med, mad = self._stats.get(str(app_type), (0.0, 0.05))
            res = feat_df.loc[idx, "normalized_residual"].to_numpy(dtype=float)
            scores[idx] = np.abs(res - med) / mad
        return scores

    def predict(self, feat_df: pd.DataFrame) -> np.ndarray:
        return self.score(feat_df) > self.mad_threshold


class CategoryIsolationForestDetector:
    """Separate Isolation Forest per appliance category with tuned decision threshold."""

    def __init__(self, contamination: float = 0.03, seed: int = 42) -> None:
        self.contamination = contamination
        self.seed = seed
        self.models: dict[str, Pipeline] = {}
        self.score_threshold: float = 0.0

    def fit(self, normal_feat_df: pd.DataFrame) -> "CategoryIsolationForestDetector":
        cols = list(APPLIANCE_ANOMALY_FEATURES)
        for app_type, sub in normal_feat_df.groupby("appliance_type"):
            pipe = Pipeline(
                [
                    ("scaler", StandardScaler()),
                    (
                        "iforest",
                        IsolationForest(
                            n_estimators=100,
                            contamination=self.contamination,
                            random_state=self.seed,
                        ),
                    ),
                ]
            )
            pipe.fit(sub[cols])
            self.models[str(app_type)] = pipe
        return self

    def score(self, feat_df: pd.DataFrame) -> np.ndarray:
        """Higher score = more anomalous (negated decision_function)."""
        cols = list(APPLIANCE_ANOMALY_FEATURES)
        scores = np.zeros(len(feat_df), dtype=float)
        for app_type, idx in feat_df.groupby("appliance_type").groups.items():
            pipe = self.models.get(str(app_type))
            if pipe is not None:
                scores[idx] = -pipe.decision_function(feat_df.loc[idx, cols])
        return scores

    def predict(self, feat_df: pd.DataFrame) -> np.ndarray:
        return self.score(feat_df) > self.score_threshold


class ForecastResidualAnomalyDetector:
    """Ridge expected-power model per category + residual threshold."""

    def __init__(self, residual_threshold: float = 0.14) -> None:
        self.residual_threshold = residual_threshold
        self.models: dict[str, Pipeline] = {}

    def fit(self, normal_feat_df: pd.DataFrame) -> "ForecastResidualAnomalyDetector":
        cols = ["is_operating", "occupancy_state", "cooling_demand", "hour_sin", "hour_cos"]
        for app_type, sub in normal_feat_df.groupby("appliance_type"):
            pipe = Pipeline([("scaler", StandardScaler()), ("ridge", Ridge(alpha=1.0))])
            pipe.fit(sub[cols], sub["normalized_power"])
            self.models[str(app_type)] = pipe
        return self

    def score(self, feat_df: pd.DataFrame) -> np.ndarray:
        cols = ["is_operating", "occupancy_state", "cooling_demand", "hour_sin", "hour_cos"]
        scores = np.zeros(len(feat_df), dtype=float)
        for app_type, idx in feat_df.groupby("appliance_type").groups.items():
            pipe = self.models.get(str(app_type))
            if pipe is not None:
                pred = pipe.predict(feat_df.loc[idx, cols])
                actual = feat_df.loc[idx, "normalized_power"].to_numpy(dtype=float)
                scores[idx] = np.abs(actual - pred)
        return scores

    def predict(self, feat_df: pd.DataFrame) -> np.ndarray:
        return self.score(feat_df) > self.residual_threshold


def generate_controlled_anomaly_dataset(
    num_days: int = 10,
    num_rooms: int = 5,
    seed: int = 101,
) -> pd.DataFrame:
    """Generate controlled appliance-level dataset with varied consumption anomalies.

    Labels (`true_anomaly`, `anomaly_category`, `severity`, `event_id`) are for
    evaluation only and never used as input features.
    """
    rng = random.Random(seed)
    start = datetime(2026, 2, 1, 0, 0, 0)
    steps_per_day = 96  # 15-min intervals
    total_steps = num_days * steps_per_day

    appliances = []
    for r in range(1, num_rooms + 1):
        rid = f"room_{r:03d}"
        appliances.append((rid, f"{rid}_ac_1", "AC", "AC", 230.0, 6.5, 0.85))
        appliances.append((rid, f"{rid}_fan_1", "FAN", "AC", 230.0, 0.35, 0.90))
        appliances.append((rid, f"{rid}_light_1", "LIGHTING", "DC", 12.0, 2.0, 1.0))

    # Schedule ~35 controlled anomaly events across the dataset
    active_events: dict[tuple[str, int], tuple[str, str, float, int]] = {}
    event_counter = 0
    for step in range(8, total_steps - 8):
        if rng.random() < 0.04:
            app = rng.choice(appliances)
            aid = app[1]
            if any((aid, s) in active_events for s in range(step - 2, step + 8)):
                continue
            event_counter += 1
            atype = rng.choice(["HIGH_CONSUMPTION", "LOW_CONSUMPTION", "ABNORMAL_STANDBY", "GRADUAL_DRIFT"])
            sev = rng.choice(["MILD", "MODERATE", "SEVERE"])
            dur = rng.randint(1, 5) if atype != "GRADUAL_DRIFT" else rng.randint(4, 7)
            sev_mult = {"MILD": 0.18, "MODERATE": 0.28, "SEVERE": 0.45}[sev]
            for k in range(dur):
                if step + k < total_steps:
                    if atype == "GRADUAL_DRIFT":
                        mult = 1.0 + sev_mult * ((k + 1) / dur)
                    elif atype == "HIGH_CONSUMPTION":
                        mult = 1.0 + sev_mult
                    elif atype == "LOW_CONSUMPTION":
                        mult = max(0.30, 1.0 - sev_mult)
                    else:  # ABNORMAL_STANDBY
                        mult = sev_mult
                    active_events[(aid, step + k)] = (atype, sev, mult, event_counter)

    rows = []
    for step in range(total_steps):
        ts = start + timedelta(seconds=step * 900)
        hour = ts.hour + ts.minute / 60.0
        temp_c = 28.0 + 6.0 * math.sin((hour - 9.0) * math.pi / 12.0) + rng.gauss(0.0, 0.5)
        cool = max(0.70, min(1.12, 0.72 + 0.40 * ((temp_c - 22.0) / 16.0)))

        for rid, aid, app_type, supply_type, v_nom, i_nom, pf in appliances:
            occupied = (ts.hour >= 19 or ts.hour <= 7) or (rng.random() < 0.35)
            is_on = True if app_type == "LIGHTING" else occupied

            v_sim = v_nom * (1.0 + rng.uniform(-0.015, 0.015))
            i_base = i_nom * (cool if app_type == "AC" else 1.0) * (1.0 + rng.uniform(-0.02, 0.02))

            ev = active_events.get((aid, step))
            if ev is not None:
                atype, sev, mult, eid = ev
                if atype == "ABNORMAL_STANDBY":
                    is_on = False
                    i_sim = i_nom * mult
                else:
                    is_on = True
                    i_sim = i_base * mult
                true_anom = 1
            else:
                atype, sev, eid = ("NORMAL", "NONE", 0)
                i_sim = i_base if is_on else 0.0
                true_anom = 0

            power_w = round(v_sim * i_sim * (1.0 if supply_type == "DC" else pf), 4)
            rows.append(
                {
                    "timestamp": ts,
                    "room_id": rid,
                    "appliance_id": aid,
                    "appliance_type": app_type,
                    "supply_type": supply_type,
                    "occupancy_state": occupied,
                    "appliance_state": is_on,
                    "voltage_v": round(v_sim, 4),
                    "current_a": round(i_sim, 4),
                    "real_power_w": power_w,
                    "synthetic_cooling_demand": round(cool, 4),
                    "true_anomaly": true_anom,
                    "anomaly_category": atype,
                    "severity": sev,
                    "event_id": eid,
                }
            )
    return pd.DataFrame(rows)


def evaluate_detector(
    name: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    event_ids: np.ndarray | None = None,
) -> ApplianceAnomalyMetrics:
    """Compute full confusion matrix, precision, recall, F1, FPR, FNR, and detection delay."""
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))
    prec = float(precision_score(y_true, y_pred, zero_division=0))
    rec = float(recall_score(y_true, y_pred, zero_division=0))
    f1 = float(f1_score(y_true, y_pred, zero_division=0))
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
    fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0

    delays = []
    if event_ids is not None:
        for eid in np.unique(event_ids):
            if eid == 0:
                continue
            mask = event_ids == eid
            preds_ev = y_pred[mask]
            hit_indices = np.where(preds_ev == 1)[0]
            if len(hit_indices) > 0:
                delays.append(int(hit_indices[0]))
    mean_delay = float(np.mean(delays)) if delays else 0.0

    return ApplianceAnomalyMetrics(
        detector_name=name,
        precision=round(prec, 4),
        recall=round(rec, 4),
        f1_score=round(f1, 4),
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        false_positive_rate=round(fpr, 4),
        false_negative_rate=round(fnr, 4),
        mean_detection_delay_steps=round(mean_delay, 2),
    )


def select_and_evaluate_appliance_detectors(
    train_seed: int = 101,
    val_seed: int = 202,
    test_seed: int = 303,
) -> tuple[object, ApplianceAnomalyMetrics, list[ApplianceAnomalyMetrics], pd.DataFrame]:
    """Train candidate detectors, tune thresholds on validation, and evaluate on test."""
    tr_df = build_appliance_anomaly_features(generate_controlled_anomaly_dataset(10, 5, seed=train_seed))
    va_df = build_appliance_anomaly_features(generate_controlled_anomaly_dataset(6, 5, seed=val_seed))
    te_df = build_appliance_anomaly_features(generate_controlled_anomaly_dataset(6, 5, seed=test_seed))

    normal_tr = tr_df[tr_df["true_anomaly"] == 0]
    y_val = va_df["true_anomaly"].to_numpy()
    y_test = te_df["true_anomaly"].to_numpy()

    candidates = [
        ("ContextualZScore", ContextualZScoreDetector(), [2.5, 3.0, 3.5, 4.0]),
        ("MADResidual", MADResidualDetector(), [3.0, 3.5, 4.0, 4.5, 5.0]),
        ("ForecastResidual(Ridge)", ForecastResidualAnomalyDetector(), [0.08, 0.10, 0.12, 0.14, 0.16]),
        ("CategoryIsolationForest", CategoryIsolationForestDetector(seed=train_seed), [-0.05, 0.0, 0.03, 0.06]),
    ]

    val_results: list[ApplianceAnomalyMetrics] = []
    best_model = None
    best_val_f1 = -1.0

    for name, model, thresholds in candidates:
        model.fit(normal_tr)
        best_thr = thresholds[0]
        best_local_f1 = -1.0
        scores_val = model.score(va_df)
        for thr in thresholds:
            preds = (scores_val > thr).astype(int)
            f1 = float(f1_score(y_val, preds, zero_division=0))
            if f1 > best_local_f1:
                best_local_f1 = f1
                best_thr = thr

        if hasattr(model, "z_threshold"):
            model.z_threshold = best_thr
        elif hasattr(model, "mad_threshold"):
            model.mad_threshold = best_thr
        elif hasattr(model, "residual_threshold"):
            model.residual_threshold = best_thr
        elif hasattr(model, "score_threshold"):
            model.score_threshold = best_thr

        val_m = evaluate_detector(
            f"{name}(thr={best_thr})", y_val, model.predict(va_df).astype(int), va_df["event_id"].to_numpy()
        )
        val_results.append(val_m)
        if val_m.f1_score > best_val_f1:
            best_val_f1 = val_m.f1_score
            best_model = model

    assert best_model is not None
    test_preds = best_model.predict(te_df).astype(int)
    test_metrics = evaluate_detector(
        best_model.__class__.__name__, y_test, test_preds, te_df["event_id"].to_numpy()
    )
    te_df = te_df.copy()
    te_df["pred_anomaly"] = test_preds
    return best_model, test_metrics, val_results, te_df
