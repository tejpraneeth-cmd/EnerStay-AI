"""Isolation Forest consumption anomaly detection and evaluation."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ANOMALY_FEATURE_COLUMNS: tuple[str, ...] = (
    "hour",
    "occupied_rooms_lag1",
    "active_ac_count_lag1",
    "hotel_power_w_lag1",
    "rolling_power_1h_w",
    "temp_c_lag1",
    "power_deviation_w",
)


@dataclass(frozen=True)
class AnomalyMetrics:
    """Evaluation metrics for consumption anomaly detection."""

    precision: float
    recall: float
    f1_score: float
    tp: int
    fp: int
    tn: int
    fn: int
    false_positive_rate: float
    false_negative_rate: float


def build_anomaly_features(feat_df: pd.DataFrame) -> pd.DataFrame:
    """Construct contextual features for consumption anomaly detection."""
    out = pd.DataFrame()
    out["hour"] = feat_df["hour"].astype(float)
    out["occupied_rooms_lag1"] = feat_df["occupied_rooms_lag1"].astype(float)
    out["active_ac_count_lag1"] = feat_df["active_ac_count_lag1"].astype(float)
    out["hotel_power_w_lag1"] = feat_df["hotel_power_w_lag1"].astype(float)
    out["rolling_power_1h_w"] = feat_df["rolling_power_1h_w"].astype(float)
    out["temp_c_lag1"] = feat_df["temp_c_lag1"].astype(float)
    out["power_deviation_w"] = (
        feat_df["hotel_power_w_lag1"] - feat_df["rolling_power_1h_w"]
    ).astype(float)
    return out


class ConsumptionAnomalyDetector:
    """Isolation Forest detector trained on normal-operation contextual features."""

    def __init__(self, contamination: float = 0.02, seed: int = 42) -> None:
        self.pipeline = Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "iforest",
                    IsolationForest(
                        n_estimators=100,
                        contamination=contamination,
                        random_state=seed,
                    ),
                ),
            ]
        )

    def fit(self, normal_feat_df: pd.DataFrame) -> "ConsumptionAnomalyDetector":
        X = build_anomaly_features(normal_feat_df)[list(ANOMALY_FEATURE_COLUMNS)]
        self.pipeline.fit(X)
        return self

    def predict_is_anomaly(self, feat_df: pd.DataFrame) -> np.ndarray:
        """Return boolean array where True indicates an ML-detected anomaly."""
        X = build_anomaly_features(feat_df)[list(ANOMALY_FEATURE_COLUMNS)]
        preds = self.pipeline.predict(X)
        return preds == -1

    def evaluate(
        self,
        eval_feat_df: pd.DataFrame,
        y_true_anomaly: np.ndarray,
    ) -> AnomalyMetrics:
        """Evaluate detector against held-out binary anomaly labels."""
        y_pred = self.predict_is_anomaly(eval_feat_df).astype(int)
        y_true = np.asarray(y_true_anomaly, dtype=int)

        cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
        tn, fp, fn, tp = (int(cm[0, 0]), int(cm[0, 1]), int(cm[1, 0]), int(cm[1, 1]))

        prec = float(precision_score(y_true, y_pred, zero_division=0))
        rec = float(recall_score(y_true, y_pred, zero_division=0))
        f1 = float(f1_score(y_true, y_pred, zero_division=0))
        fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0
        fnr = float(fn / (fn + tp)) if (fn + tp) > 0 else 0.0

        return AnomalyMetrics(
            precision=round(prec, 4),
            recall=round(rec, 4),
            f1_score=round(f1, 4),
            tp=tp,
            fp=fp,
            tn=tn,
            fn=fn,
            false_positive_rate=round(fpr, 4),
            false_negative_rate=round(fnr, 4),
        )
